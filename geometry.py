"""Region meshing after raster classification. Coordinates in grid units."""
from __future__ import annotations
import ctypes as C
from ctypes.util import find_library
from fractions import Fraction
import io, re, zipfile
from xml.sax.saxutils import quoteattr, escape
import numpy as np
from messages import UserError

BEVEL_GRID_SCALE = 2
INVALID_XML_CHARACTERS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
COLOR_NAMES = (
    ("Black", (16, 16, 16)), ("White", (250, 250, 250)), ("Grey", (127, 127, 127)),
    ("Red", (205, 32, 45)), ("Orange", (244, 126, 28)), ("Yellow", (241, 212, 45)),
    ("Green", (56, 141, 57)), ("Lime", (155, 206, 52)), ("Teal", (29, 151, 145)),
    ("Blue", (39, 93, 204)), ("Navy", (24, 43, 101)), ("Cyan", (56, 196, 224)),
    ("Violet", (113, 62, 172)), ("Pink", (226, 114, 173)), ("Brown", (121, 71, 45)),
    ("Beige", (223, 195, 154)),
)


def material_part_name(color, name):
    channels = bytes.fromhex(color[1:])
    shade, _ = min(COLOR_NAMES, key=lambda entry: sum(
        (a-b)**2 for a,b in zip(channels, entry[1])
    ))
    description = INVALID_XML_CHARACTERS.sub("", name).strip()
    label = f"{shade} {color.upper()}"
    return f"{label} - {description}" if description and description.upper() != color.upper() else label

def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def area2(r):
    return sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(r,r[1:]+r[:1]))
def simplify(r):
    return [b for a,b,c in zip(r[-1:]+r[:-1],r,r[1:]+r[:1]) if cross(a,b,c)!=0]
def bad_corners(a):
    p,q,r,s=a[:-1,:-1],a[:-1,1:],a[1:,:-1],a[1:,1:]
    return ((p==s)&(p!=q)&(p!=r))|((q==r)&(q!=p)&(q!=s))
def resolve_corners(a):
    """Eliminate diagonal-only contacts with a local 3x refinement and 2x2 corner blocks."""
    bad=bad_corners(a)
    if not bad.any(): return a,0
    yy,xx=np.nonzero(bad)
    b=a.repeat(3,0).repeat(3,1)
    # A corner patch is smaller than the original pixel. At adjacent corners patches
    # are disjoint, and the original pixel's central cell always remains unchanged.
    chosen=a[yy,xx]
    for dy in (2,3):
        for dx in (2,3):
            b[3*yy+dy,3*xx+dx]=chosen
    if bad_corners(b).any(): raise UserError("diagonalContacts")
    return b,len(yy)

def bevel_corners(labels):
    """Mark the minority quadrant (1–4) at each interior two-colour right angle."""
    cells = (labels[:-1,:-1], labels[:-1,1:], labels[1:,:-1], labels[1:,1:])
    corners = np.zeros(cells[0].shape, dtype=np.uint8)
    for quadrant, minority in enumerate(cells):
        a, b, c = (cell for index, cell in enumerate(cells) if index != quadrant)
        corners[(minority != a) & (a == b) & (b == c)] = quadrant + 1
    return corners

def bevel_rings(outlines, corners):
    """Replace marked corners with shared diagonals between edge midpoints."""
    h, w = corners.shape
    result = []
    for ring in outlines:
        points = []
        for i, (x, y) in enumerate(ring):
            point = (BEVEL_GRID_SCALE*x, BEVEL_GRID_SCALE*y)
            if 0 < x <= w and 0 < y <= h and corners[y-1, x-1]:
                for nx, ny in (ring[i-1], ring[(i+1) % len(ring)]):
                    points.append((point[0] + (nx > x) - (nx < x),
                                   point[1] + (ny > y) - (ny < y)))
            else:
                points.append(point)
        # Two adjacent bevels can meet at the same midpoint.
        points = [b for a, b in zip(points[-1:] + points[:-1], points) if a != b]
        result.append(simplify(points))
    return result

def rings(mask):
    p=np.pad(mask,1,constant_values=False)
    b,l,t,r=(mask&~p[:-2,1:-1],mask&~p[1:-1,:-2],mask&~p[2:,1:-1],mask&~p[1:-1,2:])
    edges={}
    for m,xa,ya,xb,yb in [(b,0,0,1,0),(r,1,0,1,1),(t,1,1,0,1),(l,0,1,0,0)]:
        for y,x in np.argwhere(m).tolist():
            a=(x+xa,y+ya);c=(x+xb,y+yb)
            if a in edges: raise UserError("outlineVertex", a)
            edges[a]=c
    out=[]
    while edges:
        start=next(iter(edges));cur=start;ring=[]
        while True:
            ring.append(cur);cur=edges.pop(cur)
            if cur==start:break
        out.append(simplify(ring))
    return out

def inside(p,r):
    x,y=p;result=False
    for (x1,y1),(x2,y2) in zip(r,r[1:]+r[:1]):
        if (y1>y)!=(y2>y) and x < x1+(x2-x1)*(y-y1)/(y2-y1):result=not result
    return result

def polygons(rs):
    outer=[]
    for r in rs:
        a=area2(r)
        if a>0:
            xs,ys=zip(*r); outer.append((r,(min(xs),min(ys),max(xs),max(ys)),a,[]))
    for h in (r for r in rs if area2(r)<0):
        x,y=h[0]
        candidates=[e for e in outer if e[1][0]<x<e[1][2] and e[1][1]<y<e[1][3] and inside((x,y),e[0])]
        if not candidates: raise UserError("outlineHole")
        min(candidates,key=lambda e:e[2])[3].append(h)
    return [(r,*hs) for r,_,_,hs in outer]

class CGeos:
    """Fallback for Linux with system GEOS when Shapely 2.1 is not installed."""
    def __init__(self):
        g=C.CDLL(find_library("geos_c") or "libgeos_c.so.1")
        P=C.c_void_p; I=C.c_int; D=C.c_double; U=C.c_uint
        def bind(n,ret,*args):
            f=getattr(g,n);f.argtypes=args;f.restype=ret;return f
        self.ctx=bind('GEOS_init_r',P)()
        self.reader=bind('GEOSWKTReader_create_r',P,P)(self.ctx)
        self.read=bind('GEOSWKTReader_read_r',P,P,P,C.c_char_p)
        self.tri=bind('GEOSConstrainedDelaunayTriangulation_r',P,P,P)
        self.num=bind('GEOSGetNumGeometries_r',I,P,P)
        self.geom=bind('GEOSGetGeometryN_r',P,P,P,I)
        self.exterior=bind('GEOSGetExteriorRing_r',P,P,P)
        self.seq=bind('GEOSGeom_getCoordSeq_r',P,P,P)
        self.getxy=bind('GEOSCoordSeq_getXY_r',I,P,P,U,C.POINTER(D),C.POINTER(D))
        self.destroy=bind('GEOSGeom_destroy_r',None,P,P)
        self.valid=bind('GEOSisValid_r',C.c_byte,P,P)
        self.rd_destroy=bind('GEOSWKTReader_destroy_r',None,P,P)
        self.finish=bind('GEOS_finish_r',None,P)
    def close(self):
        self.rd_destroy(self.ctx,self.reader);self.finish(self.ctx)
    def triangles(self,poly):
        wkt=('POLYGON('+','.join('('+','.join(f'{x} {y}' for x,y in r+r[:1])+')' for r in poly)+')').encode()
        g=self.read(self.ctx,self.reader,wkt)
        tg=None
        try:
            if not g or self.valid(self.ctx,g)!=1: raise UserError("invalidPolygon")
            tg=self.tri(self.ctx,g)
            if not tg: raise UserError("triangulationFailed")
            for i in range(self.num(self.ctx,tg)):
                sq=self.seq(self.ctx,self.exterior(self.ctx,self.geom(self.ctx,tg,i)))
                tri=[]
                for j in range(3):
                    x,y=C.c_double(),C.c_double()
                    if not self.getxy(self.ctx,sq,j,C.byref(x),C.byref(y)): raise UserError("triangulationCoordinates")
                    tri.append((round(x.value),round(y.value)))
                yield tri
        finally:
            if tg:self.destroy(self.ctx,tg)
            if g:self.destroy(self.ctx,g)

class Triangulator:
    def __init__(self):
        self.fallback=None
        try:
            from shapely import constrained_delaunay_triangles
            from shapely.geometry import Polygon
            self.fn=constrained_delaunay_triangles;self.Polygon=Polygon
        except ImportError:
            try: self.fallback=CGeos()
            except (OSError,AttributeError) as e:
                raise UserError("shapelyRequired") from e
    def close(self):
        if self.fallback:self.fallback.close()
    def polygon_triangles(self,poly):
        if self.fallback: yield from self.fallback.triangles(poly);return
        g=self.Polygon(poly[0],poly[1:])
        if not g.is_valid: raise UserError("invalidPolygon")
        for t in self.fn(g).geoms:
            yield [(round(x),round(y)) for x,y in list(t.exterior.coords)[:3]]
    def tris(self,rs,expected):
        out=[]
        for poly in polygons(rs):
            for a,b,c in self.polygon_triangles(poly):
                ar=cross(a,b,c)
                if not ar: raise UserError("zeroTriangle")
                out.append((a,b,c) if ar>0 else (a,c,b))
        if sum(cross(*t) for t in out)!=2*expected:raise UserError("triangulationArea")
        return out

class Mesh:
    def __init__(self):self.verts=[];self.tris=[];self.index={}
    def vertex(self,p):
        if p not in self.index:self.index[p]=len(self.verts);self.verts.append(p)
        return self.index[p]
    def tri(self,a,b,c):self.tris.append(tuple(self.vertex(p) for p in (a,b,c)))
    def horizontal(self,tris,z,up):
        for a,b,c in tris:
            if not up:b,c=c,b
            self.tri((*a,z),(*b,z),(*c,z))
    def walls(self,r,zlow,zhigh):
        for a,b in zip(r,r[1:]+r[:1]):
            self.tri((*a,zlow),(*b,zlow),(*b,zhigh))
            self.tri((*a,zlow),(*b,zhigh),(*a,zhigh))
    def check(self,sx,sy,expected):
        v=np.asarray(self.verts,dtype=float);v[:,0]*=sx;v[:,1]*=sy
        t=np.asarray(self.tris)
        e=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=0)
        es=np.sort(e,axis=1)
        _,idx,cnt=np.unique(es,axis=0,return_inverse=True,return_counts=True)
        if np.any(cnt!=2):raise UserError("meshOpen")
        if np.any(np.bincount(idx,weights=np.where(e[:,0]<e[:,1],1,-1))!=0):
            raise UserError("meshOrientation")
        a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]
        if np.any(np.linalg.norm(np.cross(b-a,c-a),axis=1)<=0):raise UserError("zeroTriangle")
        vol=np.einsum('ij,ij->i',a,np.cross(b,c)).sum()/6
        if not np.isclose(vol,expected,rtol=1e-8,atol=1e-5):raise UserError("meshVolume", vol, expected)
        return float(vol)

def perimeter_of(rings_,w,h):
    pts={(0,0),(w,0),(w,h),(0,h)}
    for r in rings_:
        pts.update((x,y) for x,y in r if x in (0,w) or y in (0,h))
    return (sorted([p for p in pts if p[1]==0])+
            sorted([p for p in pts if p[0]==w and p[1]!=0],key=lambda p:p[1])+
            sorted([p for p in pts if p[1]==h and p[0]!=w],reverse=True)+
            sorted([p for p in pts if p[0]==0 and p[1] not in (0,h)],key=lambda p:-p[1]))

class FootprintClip:
    """One reusable XY overlay per export, in the same integer space as the triangulator."""

    def __init__(self, w, h, outline):
        import shapely
        from footprint import UNITS
        self.xs = [round(i*outline.width*UNITS/w) for i in range(w+1)]
        self.ys = [round(i*outline.height*UNITS/h) for i in range(h+1)]
        self.layers = {}
        # Raster rows were reversed above. Convert the top-left image outline to Cartesian Y.
        if hasattr(outline, "outer"):
            # Avoid coincident edges in the material and mask grids. If a
            # material junction touches a mask corner exactly it can create a
            # four-way wall. Keep the displacement below the mesh tolerance.
            self.xs[1:-1] = [x+101 for x in self.xs[1:-1]]
            self.ys[1:-1] = [y+103 for y in self.ys[1:-1]]
            self.outer = outline.outer
            self.window = outline.window
            self.layers = outline.regions
            self.border = None
            return
        top = self.ys[-1]
        self.outer = shapely.Polygon([(x, top-y) for x,y in outline.boundary()])
        self.window = self.outer
        self.border = None
        if outline.frame:
            # An inset follows the arc even when the four straight sides vanish.
            self.window = shapely.set_precision(self.outer.buffer(-outline.frame*UNITS), 1)
            self.border = shapely.difference(self.outer, self.window, grid_size=1)

    def clip(self, paths, include_frame, layers=()):
        import shapely
        pieces = []
        for outer, *holes in polygons(paths):
            coords = [[(self.xs[x],self.ys[y]) for x,y in ring] for ring in [outer,*holes]]
            part = shapely.Polygon(coords[0], coords[1:])
            cut = shapely.intersection(part, self.window, grid_size=1)
            pieces.extend(p for p in shapely.get_parts(cut) if p.geom_type=="Polygon" and p.area)
        if include_frame and self.border is not None:
            pieces.append(self.border)
        if include_frame or layers:
            from masks import polygons_only
            pieces = list(polygons_only(shapely.union_all([*pieces,*layers], grid_size=1)))
        result = []
        for piece in pieces:
            for index,ring in enumerate([piece.exterior, *piece.interiors]):
                points = [(round(x),round(y)) for x,y in ring.coords[:-1]]
                if (area2(points)>0) != (index==0):
                    points.reverse()
                result.append(points)
        return result


def shared_loops(paths):
    """Cancel opposite interface edges; keep every outer junction for the backing."""
    edges = set()
    for ring in paths:
        for a,b in zip(ring, ring[1:]+ring[:1]):
            if (b,a) in edges:
                edges.remove((b,a))
            else:
                edges.add((a,b))
    following = dict(edges)
    if not following or len(following) != len(edges):
        raise UserError("meshOpen")
    loops = []
    while following:
        loop = [next(iter(following))]
        while loop[-1] in following:
            loop.append(following.pop(loop[-1]))
        if loop.pop() != loop[0]:
            raise UserError("meshOpen")
        loops.append(loop)
    return loops


def shared_perimeter(paths):
    loops = shared_loops(paths)
    if len(loops)!=1:
        raise UserError("meshOpen")
    return loops[0]


def build_meshes(labels,palette,width,height,thickness,depth,back_color,*,smooth=False,outline=None):
    """Return one manifold mesh per material, merging backing and matching front material."""
    if thickness<=0 or depth<=0 or depth>thickness:raise UserError("invalidDepth")
    labels=labels[::-1,:] # image row => Cartesian Y
    h,w=labels.shape
    transitions=int(np.count_nonzero(labels[:,:-1]!=labels[:,1:])+np.count_nonzero(labels[:-1,:]!=labels[1:,:]))
    if transitions>1_000_000:raise UserError("meshComplex")
    corners = bevel_corners(labels) if smooth else None
    if corners is not None:
        # Keep edge midpoints on an integer grid for triangulation.
        w *= BEVEL_GRID_SCALE
        h *= BEVEL_GRID_SCALE
    if outline:
        from footprint import UNITS
        x_size,y_size=round(width*UNITS),round(height*UNITS)
        sx,sy=width/x_size,height/y_size
        clipper=FootprintClip(w,h,outline)
        footprint_area=clipper.outer.area*sx*sy
        if hasattr(outline, "outer"):
            # Preserve source pitch even when the bounds extend beyond the original.
            x_size,y_size=outline.size
            x_size,y_size=round(x_size*UNITS),round(y_size*UNITS)
            sx=sy=1/UNITS
    else:
        x_size,y_size=w,h
        sx,sy=width/w,height/h
        footprint_area=width*height
    base=thickness-depth
    colors=list(palette)
    if outline:
        colors.extend(c for c in clipper.layers if c not in colors)
    backing=None
    if base>1e-9:
        if back_color in colors: backing=colors.index(back_color)
        else: backing=len(colors);colors.append(back_color)
    tri=Triangulator()
    result=[]
    try:
        for i,col in enumerate(colors):
            mask=labels==i
            area=int(mask.sum())
            is_frame = outline and outline.frame and col==outline.frame_color
            layers = clipper.layers if outline else {}
            if not area and i!=backing and not is_frame and col not in layers:continue
            r=rings(mask)
            if corners is not None:
                r = bevel_rings(r, corners)
                area = sum(map(area2, r)) / 2
            if outline:
                r=clipper.clip(r,is_frame, [layers[col]] if col in layers else [])
                area=Fraction(sum(map(area2,r)),2)
                if not area and i!=backing:
                    continue
            ts=tri.tris(r,area)
            m=Mesh()
            if outline and i==backing and mask.all() and not hasattr(outline, "outer"):
                m.horizontal(ts,0,False)
                m.horizontal(ts,thickness,True)
                for ring in r:m.walls(ring,0,thickness)
            elif i==backing:
                other=~mask;ri=rings(other)
                if corners is not None:
                    ri = bevel_rings(ri, corners)
                    other_area = w*h - area
                else:
                    other_area = int(other.sum())
                if outline:
                    ri=clipper.clip(ri,not is_frame, [part for c,part in layers.items() if c!=col])
                    other_area=Fraction(sum(map(area2,ri)),2)
                ti=tri.tris(ri,other_area)
                if outline and hasattr(outline, "outer"):
                    # Use every boundary vertex from the material interfaces. A mask can
                    # have multiple islands, holes or concavities with no common centre.
                    loops = shared_loops(r+ri)
                    # Retain interface vertices on the bottom as well. A second
                    # triangulation of the union can drop collinear seam endpoints.
                    m.horizontal(ts,0,False)
                    m.horizontal(ti,0,False)
                    for loop in loops:
                        m.walls(loop,0,base)
                else:
                    perimeter=shared_perimeter(r+ri) if outline else perimeter_of(r+ri,w,h)
                    center=(x_size/2,y_size/2)
                    m.horizontal([(center,a,b) for a,b in zip(perimeter,perimeter[1:]+perimeter[:1])],0,False)
                    m.walls(perimeter,0,base)
                m.horizontal(ti,base,True)
                m.horizontal(ts,thickness,True)
                for ring in r:m.walls(ring,base,thickness)
            else:
                m.horizontal(ts,base,False);m.horizontal(ts,thickness,True)
                for ring in r:m.walls(ring,base,thickness)
            expected=area*sx*sy*depth+(footprint_area*base if i==backing else 0)
            if outline and hasattr(outline, "bounds"):
                left, bottom = outline.bounds[:2]
                m.verts = [(x-left,y-bottom,z) for x,y,z in m.verts]
            vol=m.check(sx,sy,expected)
            result.append((col,m,vol,i==backing))
    finally: tri.close()
    if not np.isclose(sum(v for _,_,v,_ in result),footprint_area*thickness,rtol=1e-8):
        raise UserError("combinedVolume")
    return result,(sx,sy,x_size,y_size)

def _slicer_settings(archive, meshes, names):
    """Prusa project volumes use inclusive face ranges and one-based tool numbers."""
    from xml.etree import ElementTree as ET

    config = ET.Element("config")
    obj = ET.SubElement(config, "object", id="2", instances_count="1")
    ET.SubElement(obj, "metadata", type="object", key="name", value="Color2Mesh")
    start = 0
    for tool, ((_, mesh, _, _), name) in enumerate(zip(meshes, names), 1):
        stop = start + len(mesh.tris)
        volume = ET.SubElement(obj, "volume", firstid=str(start), lastid=str(stop-1))
        for key, value in (("name", name), ("volume_type", "ModelPart"), ("extruder", str(tool))):
            ET.SubElement(volume, "metadata", type="volume", key=key, value=value)
        start = stop
    archive.writestr("Metadata/Slic3r_PE_model.config", ET.tostring(config, encoding="utf-8", xml_declaration=True))
    # Transfer only the palette. The destination supplies the printer and print profile.
    colours = ";".join(col.upper() for col, *_ in meshes)
    archive.writestr("Metadata/Slic3r_PE.config",
                     f"; generated by Color2Mesh\n\n; extruder_colour = {colours}\n; filament_colour = {colours}\n")


def export_3mf(labels,palette,settings,preview,names=None,title="Color2Mesh",*,outline=None,easyprint=False):
    width,height,thickness,depth=(settings[k] for k in ("width","height","thickness","depth"))
    from footprint import footprint
    meshes,(sx,sy,w,h)=build_meshes(labels,palette,width,height,thickness,depth,settings["backColor"],
                                    smooth=settings.get("smooth", False),outline=outline or footprint(settings))
    ns='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
    names=names or {}
    title = INVALID_XML_CHARACTERS.sub("", title) or "Color2Mesh"
    mesh_names=[]
    frame = settings.get("frameColor") if settings.get("frameWidth") else None
    for col,_,_,back in meshes:
        label = material_part_name(col, names.get(col, "Frame" if col == frame else ""))
        mesh_names.append(label + (" (backing)" if back else ""))
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        types = '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="png" ContentType="image/png"/></Types>'
        if easyprint:
            types = types.replace('</Types>', '<Default Extension="config" ContentType="application/octet-stream"/></Types>')
            _slicer_settings(z,meshes,mesh_names)
        z.writestr('[Content_Types].xml',types)
        z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/><Relationship Target="/Metadata/thumbnail.png" Id="rel1" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/></Relationships>')
        z.writestr('Metadata/thumbnail.png',preview)
        with z.open('3D/3dmodel.model','w') as f:
            def wr(s):f.write(s.encode('utf-8'))

            def write_faces(part, shift=0, material=""):
                for start in range(0,len(part.tris),10000):
                    wr(''.join(f'<triangle v1="{a+shift}" v2="{b+shift}" v3="{c+shift}"{material}/>'
                               for a,b,c in part.tris[start:start+10000]))

            extra = ' xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06"' if easyprint else ''
            wr(f'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" xmlns="{ns}"{extra}><metadata name="Title">{escape(title)}</metadata>')
            if easyprint:
                wr('<metadata name="slic3rpe:Version3mf">1</metadata><metadata name="Application">Color2Mesh</metadata>')
            wr('<resources><basematerials id="1">')
            for (col,*_),name in zip(meshes,mesh_names):
                wr(f'<base name={quoteattr(name)} displaycolor="{col.upper()}FF"/>')
            wr('</basematerials>')
            if easyprint:
                # A single build item with independent vertex ranges, even for
                # touching materials. No welding or physical joins between islands.
                wr('<object id="2" type="model" name="Color2Mesh" pid="1" pindex="0"><mesh><vertices>')
            for i,(col,m,v,back) in enumerate(meshes):
                if not easyprint:
                    wr(f'<object id="{i+2}" type="model" name={quoteattr(mesh_names[i])} pid="1" pindex="{i}"><mesh><vertices>')
                # Rotate around X by 180 degrees for face-down orientation (no mirror).
                down=settings.get('orientation')=='down'
                for start in range(0,len(m.verts),10000):
                    if down:
                        wr(''.join(f'<vertex x="{x*sx:.7f}" y="{(h-y)*sy:.7f}" z="{thickness-z:.7f}"/>' for x,y,z in m.verts[start:start+10000]))
                    else:
                        wr(''.join(f'<vertex x="{x*sx:.7f}" y="{y*sy:.7f}" z="{z:.7f}"/>' for x,y,z in m.verts[start:start+10000]))
                if not easyprint:
                    wr('</vertices><triangles>')
                    write_faces(m)
                    wr('</triangles></mesh></object>')
            if easyprint:
                wr('</vertices><triangles>')
                first_vertex = 0
                for index,(_,part,_,_) in enumerate(meshes):
                    write_faces(part, first_vertex, f' pid="1" p1="{index}"')
                    first_vertex += len(part.verts)
                wr('</triangles></mesh></object>')
            root=2
            if not easyprint:
                root=len(meshes)+2
                wr(f'<object id="{root}" type="model" name={quoteattr(title)}><components>')
                for i in range(len(meshes)):wr(f'<component objectid="{i+2}"/>')
                wr('</components></object>')
            wr(f'</resources><build><item objectid="{root}"/></build></model>')
    return out.getvalue(),[{"color":col,"triangles":len(m.tris),"volume":round(v,5),"backing":b} for col,m,v,b in meshes]
