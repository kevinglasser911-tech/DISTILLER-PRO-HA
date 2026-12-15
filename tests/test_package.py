import ast
import importlib.util
import json
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
COMP=ROOT/'custom_components/distiller_pro'
spec=importlib.util.spec_from_file_location('distiller_api_test',COMP/'api.py')
api=importlib.util.module_from_spec(spec); spec.loader.exec_module(api)
KEY='a'*32
class Response:
    def __init__(self,status,data): self.status=status; self.data=data
    async def __aenter__(self): return self
    async def __aexit__(self,*args): return False
    def raise_for_status(self):
        if self.status>=400: raise ValueError('HTTP error')
    async def json(self): return self.data
class Session:
    def __init__(self,status=200,data=None):
        self.response=Response(status,data or {'schema':1,'id':'0123456789ab','state':{'firmware':'V1.1.26-C3'}})
    def get(self,url,**kw):
        assert url=='http://192.168.1.50/api/ha/local/state'
        assert kw['headers']=={'X-Thermo-Key':KEY}
        assert kw['allow_redirects'] is False
        assert kw['timeout'].total==5
        return self.response
class PackageTest(unittest.IsolatedAsyncioTestCase):
    async def test_success(self): self.assertEqual((await api.fetch_state(Session(),'192.168.1.50',KEY))['schema'],1)
    async def test_forbidden(self):
        with self.assertRaises(api.InvalidAuth): await api.fetch_state(Session(403),'192.168.1.50',KEY)
    async def test_bad_key(self):
        with self.assertRaises(api.InvalidAuth): await api.fetch_state(Session(),'192.168.1.50','wrong')
    async def test_bad_schema(self):
        with self.assertRaises(ValueError): await api.fetch_state(Session(data={'schema':2}),'192.168.1.50',KEY)
    async def test_bad_identity(self):
        with self.assertRaises(ValueError): await api.fetch_state(Session(data={'schema':1,'id':'bad','state':{'firmware':'x'}}),'192.168.1.50',KEY)
    async def test_redirect(self):
        with self.assertRaises(ValueError): await api.fetch_state(Session(302),'192.168.1.50',KEY)
    def test_private_host(self):
        self.assertEqual(api.validate_host('192.168.1.50'),'192.168.1.50')
        for host in ['8.8.8.8','127.0.0.1','169.254.1.1','0.0.0.0','http://192.168.1.50']:
            with self.assertRaises(ValueError): api.validate_host(host)
    def test_package(self):
        manifest=json.loads((COMP/'manifest.json').read_text())
        self.assertEqual(manifest['domain'],COMP.name); self.assertEqual(manifest['version'],'0.2.3')
        self.assertEqual(manifest['iot_class'],'local_polling')
        self.assertEqual(list(manifest),['domain','name']+sorted(set(manifest)-{'domain','name'}))
        self.assertTrue((ROOT/'hacs.json').exists())
        keys=[]
        for p in COMP.glob('*.py'): ast.parse(p.read_text())
        for name in ['sensor.py','binary_sensor.py']:
            tree=ast.parse((COMP/name).read_text())
            for n in tree.body:
                if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='DESCRIPTIONS' for t in n.targets): keys.extend(x[0] for x in ast.literal_eval(n.value))
        self.assertEqual(len(keys),30); self.assertEqual(len(set(keys)),30)
        for lang in ['en','ru']: json.loads((COMP/'translations'/f'{lang}.json').read_text())
        for name in ['icon','logo','dark_icon','dark_logo']:
            for scale in ['', '@2x']:
                self.assertTrue((COMP/'brand'/f'{name}{scale}.png').read_bytes().startswith(b'\x89PNG'))

class NameTest(unittest.TestCase):
    def test_labels(self):
        spec = importlib.util.spec_from_file_location('names', COMP/'names.py')
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        sample = {'names':['Куб','Колонна','Холодильник']}
        self.assertEqual(mod.entity_label(sample,'t1','Канал 1'),'Куб')
        self.assertEqual(mod.entity_label(sample,'rate2','Тренд 2'),'Тренд · Колонна')
        self.assertEqual(mod.entity_label(sample,'sensor3','Датчик 3'),'Датчик · Холодильник')
        sample['names'][0]='Бак'
        self.assertEqual(mod.entity_label(sample,'t1','Канал 1'),'Бак')
        self.assertEqual(mod.entity_label(sample,'battery','Заряд'),'Заряд')
        for bad in [{},{'names':'bad'},{'names':['Куб',None,'Третий']}]:
            self.assertIsNone(mod.channel_names(bad))
            self.assertEqual(mod.entity_label(bad,'t1','Канал 1'),'Канал 1')


class ControllerTests(unittest.TestCase):
    def test_private_hosts(self):
        for host in ("10.0.0.1", "172.16.0.1", "172.31.255.254", "192.168.1.1"):
            self.assertEqual(api.validate_host(f" {host} "), host)
        for host in ("172.15.0.1", "172.32.0.1", "192.0.2.1", "127.0.0.1",
                     "169.254.1.1", "255.255.255.255", "8.8.8.8", "::1"):
            with self.subTest(host=host), self.assertRaises(ValueError):
                api.validate_host(host)

    def test_binary_readings(self):
        for field in ("alarm", "warning", "fault", "battery_low", "battery_critical"):
            for value in (0, 1, None, "1", -1, 2, False, 1.0, []):
                state = {"firmware": "1.1.32", "t1": 21, field: value}
                result = api.validate_state(dict(schema=1, id="abcdef123456", state=state))
                expected = value if type(value) is int and value in (0, 1) else None
                self.assertIs(result["state"][field], expected)
                self.assertEqual(result["state"]["t1"], 21)

    def test_invalid_response(self):
        data = dict(schema=1, id="abcdef123456", state={"firmware": "1.1.32"})
        for change in (dict(schema=True), dict(schema=1.0), dict(id="bad"),
                       dict(state=None), dict(state={"firmware": " "}), dict(state={})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                api.validate_state(data | change)

    def test_device_sections(self):
        tree = ast.parse((COMP / "sensor.py").read_text())
        metadata = {
            node.targets[0].id: ast.literal_eval(node.value)
            for node in tree.body
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
        }
        sensors = {item[0] for item in metadata["DESCRIPTIONS"]}
        primary = {"t1", "t2", "t3", "battery", "process_seconds", "mode_text"}
        self.assertEqual(metadata["DIAGNOSTIC_KEYS"], sensors - primary)
        self.assertEqual(len(metadata["DIAGNOSTIC_KEYS"]), 19)
        self.assertLessEqual(metadata["ICONS"].keys(), sensors)
        self.assertTrue(all(icon.startswith("mdi:") for icon in metadata["ICONS"].values()))
