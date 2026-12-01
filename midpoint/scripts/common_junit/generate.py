"""Generate the shared one-shot or one bounded repair using the project backend."""
from study import *
import json,os
from migration_lab.storage import save_json
from migration_lab.backends import GeminiBackend
from migration_lab.budget import SpendBudget
from migration_lab.credentials import load_key,validate_key

def generate(lib,folder,question):
 folder.mkdir(parents=True,exist_ok=True)
 candidate=folder/'candidate.py'
 if candidate.exists():return candidate
 if not os.getenv('GEMINI_API_KEY'):
  for line in (ROOT/'.env').read_text().splitlines():
   k,_,v=line.partition('=')
   if k.strip()=='GEMINI_API_KEY':os.environ[k.strip()]=validate_key(v.strip().strip('"\''),'gemini')
 load_key(provider='gemini')
 save_json(folder/'prompt.json',{'prompt':question})
 prior=sum(json.loads(p.read_text())['accounted_usd'] for d in (OUT,ROOT/'evidence/matched-native-trial-002',ROOT/'evidence/matched-native-trial-001') for p in d.glob('**/spend.json'))
 budget=SpendBudget(min(.65,5.2-prior),1.5,9,folder/'spend.json')
 result=GeminiBackend('gemini-3.5-flash','low',budget).generate(lib,0,question,timeout=180,max_output_tokens=12288)
 save_json(folder/'response.json',result);candidate.write_text(result['code'])
 print(lib,folder.name,'generated',flush=True)
 return candidate

if __name__=='__main__':
 from migration_lab.storage import save_json
 save_json(OUT/'protocol.json',{'tests':TESTS,'java_classes':SOURCES,'contract':CONTRACT,'max_retries_per_arm':2,'metric':'passed held-out JUnit methods / eligible held-out methods; report blocked imports separately'})
 for lib in TESTS:generate(lib,OUT/lib/'initial',prompt(lib))
