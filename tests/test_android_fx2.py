"""FX2-specific plans and offline refusals; never opens a physical camera."""
import json, sys, tempfile, unittest, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'android/python'))
from opengate_android import fx2_adapter as fx2
from opengate_android.live_runner import execute_companion_run, query_companion_state
class FX2Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)/'kit'
  zipfile.ZipFile(ROOT/'android/app/src/main/assets/opengate_kit.zip').extractall(cls.root)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def setUp(self):
  self.sessions=Path(tempfile.mkdtemp(dir=self.tmp.name));self.events=[]
 def run_fx2(self,action='express-apply',packs='mp4_3x2,screen_3x2,ddxbase',**kw):
  return json.loads(execute_companion_run(self.root,self.sessions,action,'fx2_101',on_event=self.events.append,packs=packs,**kw))
 def test_combined_apply_restore_ntsc_pal_and_no_studio_module_leak(self):
  import ct6_level1_run
  prior=ct6_level1_run
  for region,family,step in (('', 'NTSC','H5'),(',fx2_pal','PAL','P5')):
   apply=self.run_fx2(packs='mp4_3x2,screen_3x2,ddxbase'+region,offline_mock=True)
   self.assertTrue(apply['ok'],apply);self.assertNotIn('error',apply)
   self.assertEqual(apply['steps_run'],['check','L13',step,'L16','L19','S16','d16','e16'])
   self.assertEqual(apply['family'],family)
   restore=self.run_fx2('express-putback',packs='mp4_3x2,screen_3x2,ddxbase'+region,offline_mock=True)
   self.assertTrue(restore['ok'],restore);self.assertEqual(restore['steps_run'][:2],['e17','d17'])
   self.assertIs(sys.modules['ct6_level1_run'],prior)
  self.assertTrue(any(e['type']=='complete' for e in self.events))
 def test_wrong_firmware_consent_and_cinema_refused_before_usb(self):
  class NoUSB:
   def __getattr__(self,name):raise AssertionError('USB called: '+name)
  for fw,consent in [('1.02',True),('1.01',False)]:
   result=self.run_fx2(usb_bridge=NoUSB(),firmware_confirmed=fw,confirm_volatile_ram=consent)
   self.assertFalse(result['ok']);self.assertIn('Nothing was sent',result['error'])
  result=self.run_fx2(packs='mp4_3x2,hdmi_3x2',offline_mock=True)
  self.assertFalse(result['ok']);self.assertIn('Cinema Full',result['error'])
 def test_cancel_before_session(self):
  cancel=self.sessions/'cancel';cancel.touch()
  r=self.run_fx2(offline_mock=True,cancel_file=cancel)
  self.assertFalse(r['ok']);self.assertTrue(r['cancelled']);self.assertFalse(any(e['type']=='complete' for e in self.events))
 def test_pins_tamper_refused(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);zipfile.ZipFile(ROOT/'android/app/src/main/assets/opengate_kit.zip').extractall(root)
   helper=next((root/'fx2_vendor').rglob('libJit_fx2_ddx16.so'));helper.write_bytes(b'bad')
   r=fx2.execute(root,self.sessions,'express-apply',True,None,None,False,None,None,None)
   self.assertFalse(r['ok']);self.assertIn('verification failed',r['error'])
 def test_query_tracks_only_fx2_summaries(self):
  self.assertTrue(self.run_fx2(offline_mock=True)['ok'])
  q=json.loads(query_companion_state(self.root,self.sessions,'fx2_101',offline_mock=True))
  self.assertEqual(q['decision'],'already_applied')
  q=json.loads(query_companion_state(self.root,self.sessions,'fx2_101',offline_mock=False))
  self.assertFalse(q['latest_session']['found'])
if __name__=='__main__':unittest.main()
