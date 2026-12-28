"""Non-clinical text-only CAIN contract."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"app"))
import cain_pausa as CP
class TestPause(unittest.TestCase):
 def test_duration_and_history(self):
  with tempfile.TemporaryDirectory() as d:
   self.assertEqual(len(CP.variants(d,"general",60,1)),1)
   self.assertFalse((Path(d)/"cain-r24").exists())
   for duration in (60,90,120):
    v=CP.variants(d,"general",duration,3)
    self.assertEqual(len(v),3)
    self.assertTrue(all(sum(x["seconds"] for x in i["steps"])==duration for i in v))
    self.assertEqual(len(set(CP.sha(x["steps"]) for x in v)),3)
    self.assertEqual(CP.load(d,v[1]["id"])[0],duration)
   self.assertTrue(CP.feedback(d,v[1]["id"],True)["ok"])
   with self.assertRaises(ValueError):CP.feedback(d,v[1]["id"],False)
   self.assertEqual(CP.variants(d,"general",120,3)[1]["graph_events"],4)
   self.assertEqual(CP.variants(d,"focus",120,3)[1]["graph_events"],0)
   with self.assertRaises(ValueError):CP.variants(d,"clinical",120,3)
if __name__=="__main__":unittest.main()
