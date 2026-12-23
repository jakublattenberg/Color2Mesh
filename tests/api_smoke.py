"""Test localhost HTTP API, requires a running server (default port 8787)."""
import argparse,io,json,re,zipfile,urllib.error,urllib.request,urllib.parse,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--url',default='http://127.0.0.1:8787/')
    parser.add_argument('--image',type=Path)
    parser.add_argument('--save',type=Path)
    parser.add_argument('--smooth',action='store_true')
    args=parser.parse_args()
    base=args.url
    html=urllib.request.urlopen(base).read().decode()
    token=re.search(r'name="app-token" content="([^"]+)"',html).group(1)
    for data, headers, code, message_key in (
        (b"{}", {}, 403, "invalidLocalRequest"),
        (b"[]", {"X-Color2Mesh-Token": token}, 400, "requestError"),
    ):
        req=urllib.request.Request(base+"api/demo",data=data,headers=headers)
        try:
            urllib.request.urlopen(req,timeout=10).close()
        except urllib.error.HTTPError as error:
            assert error.code==code
            assert json.load(error)["messageKey"]==message_key
        else:
            raise AssertionError("Invalid local request accepted")
    def request(endpoint,body,raw=False,binary=False,extra=None):
        data=body if raw else json.dumps(body).encode()
        headers={'X-Color2Mesh-Token':token,'Content-Type':'application/octet-stream' if raw else 'application/json'}
        if extra:headers.update(extra)
        req=urllib.request.Request(base+'api/'+endpoint,data=data,headers=headers)
        with urllib.request.urlopen(req,timeout=300) as r:
            res=r.read()
            return res if binary else json.loads(res)
    if args.image:
        result=request('upload',args.image.read_bytes(),raw=True,extra={'X-Filename':urllib.parse.quote(args.image.name)})
    else:
        result=request('demo',{})
    print('Loaded',result['name'],result['width'],result['height'],result['palette'])
    colors=result['palette']
    width=300; height=width*result['height']/result['width']
    settings={'width':width,'height':height,'thickness':2.4,'depth':.8,'pitch':.3,'minArea':.4,'backColor':'#0B0B0A','orientation':'down'}
    if args.smooth:
        settings['smooth'] = True
    preview=request('preview',dict(sourceId=result['id'],sourcePalette=colors,targetPalette=colors,settings=settings))
    if args.smooth:
        assert preview['settings']['smooth'] is True
    print('Preview',preview['stats'])
    data=request('export',dict(previewId=preview['id'],format='3mf'),binary=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None
        e=ET.fromstring(z.read('3D/3dmodel.model'))
        vertices=np.array([[float(a.attrib[k]) for k in ('x','y','z')] for a in e.findall('.//{*}vertex')])
        np.testing.assert_allclose(vertices.max(0)-vertices.min(0),[width,height,2.4])
        assert len(e.findall('.//{*}component'))==len(preview['stats']['materials'])
    if args.save:args.save.write_bytes(data)
    print('Exported valid archive:',len(data),'bytes')
if __name__=='__main__':main()
