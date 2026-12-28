from pathlib import Path
import json,base64,shutil,urllib.request
p=Path('public')
if not (p/'reference.jpg').exists():
    urllib.request.urlretrieve('https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer/exportImage?bbox=-96.759,35.940,-96.750,35.9473&bboxSR=4326&imageSR=3857&size=1300,1300&format=jpg&f=image',p/'reference.jpg')
if not (p/'snapshot.json').exists():
    shutil.copy('../monitoring/current.json',p/'snapshot.json')
assets={'/'+k:[t,base64.b64encode((p/k).read_bytes()).decode()] for k,t in [('index.html','text/html; charset=utf-8'),('app.js','text/javascript; charset=utf-8'),('snapshot.json','application/json'),('volume.json','application/json'),('outcomes.json','application/json'),('reference.jpg','image/jpeg')]}
for file in ['flows.json','radar.json','land.svg','registry.json','Cushing.json','Houston.json','Rotterdam.json','Fujairah.json','Singapore.json']:
    if not (p/file).exists():
        shutil.copy(Path('../monitoring')/('' if file=='registry.json' else 'hubs')/file,p/file)
    assets['/'+file]=['image/svg+xml' if file.endswith('.svg') else 'application/json',base64.b64encode((p/file).read_bytes()).decode()]
Path('worker').mkdir(exist_ok=True)
Path('worker/index.js').write_text('const assets='+json.dumps(assets)+'\n'+Path('server.js').read_text())
