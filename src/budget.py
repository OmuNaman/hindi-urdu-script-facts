"""Conservative cumulative reservations; failed attempts keep their reservation."""
import json,datetime
from pathlib import Path
from filelock import FileLock

def reserve(label,n_gpus,timeout_s,path='budget_ledger.json'):
 path=Path(path)
 with FileLock(str(path)+'.lock'):
  ledger=json.loads(path.read_text()) if path.exists() else {'ceiling_usd':220,'reservations':[]}
  cost=n_gpus*(timeout_s+180)/3600*6
  settlement=ledger.get('metered_settlement')
  if settlement:
   covered=settlement['covered_reservation_count']
   used=settlement['project_metered_usd']+settlement['unreported_and_storage_allowance_usd']
   used+=sum(r['reserved_usd'] for r in ledger['reservations'][covered:])
  else:used=sum(r['reserved_usd'] for r in ledger['reservations'])
  if used+cost>ledger['ceiling_usd']:raise RuntimeError('Compute reservation ceiling exceeded')
  ledger['reservations'].append({'label':label,'n_gpus':n_gpus,'timeout_s':timeout_s,'reserved_usd':cost,
                                'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
  path.write_text(json.dumps(ledger,indent=2));return used+cost
