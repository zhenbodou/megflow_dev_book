"""Focused positive/negative tests for the finite static graph audit, not graph compilation."""
from pathlib import Path
import subprocess,sys,tempfile,unittest
SCRIPT=Path(__file__).with_name('check_card.py')
def fixture(extra='',new=True,wrong_mode=False):
 text=extra+'\n'+''.join('[[nodes]]\nty="CropSkeletonAttrInference"\n' for _ in range(2))
 for mode in ['image','video']:
  text+='[[graphs]]\nname="'+('image' if wrong_mode else mode)+'"\n'
  for card in ['uncovered_skin','uncleaned_car','fire']+(['uncovered_skin_lab'] if new else []):
   event='UNCOVERED_SKIN_LAB' if card.endswith('_lab') else card.upper()
   text+='[[graphs.nodes]]\nty="AlarmV2"\nname="'+card+'"\nevent_config_path="{{WORKSPACE}}/configs/'+mode+'/'+card+'.json"\n[graphs.nodes.params.alert_kind]\nai-paas="'+event+'"\n'
 return text
class Tests(unittest.TestCase):
 def check(self,text):
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'ppls/v3.0.0/bw10/building_all.toml';path.parent.mkdir(parents=True);path.write_text(text)
   return subprocess.run([sys.executable,str(SCRIPT),folder],capture_output=True,text=True)
 def test_known_templates_and_card(self):self.assertEqual(self.check(fixture('width={{ WIDTH }}\nkey={{ KEY_FRAME_ONLY }}')).returncode,0)
 def test_unknown_template_rejected(self):
  p=self.check(fixture('unknown={{ NOT_PROVIDED }}'));self.assertNotEqual(p.returncode,0);self.assertIn('unknown graph template',p.stderr)
 def test_missing_card(self):self.assertNotEqual(self.check(fixture(new=False)).returncode,0)
 def test_modes_must_both_exist(self):self.assertNotEqual(self.check(fixture(wrong_mode=True)).returncode,0)
if __name__=='__main__':unittest.main()
