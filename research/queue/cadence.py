"""One scheduled batch per UTC start hour, regardless of delayed or duplicate triggers."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys


def slot(now):
    return now.astimezone(timezone.utc).strftime('%Y-%m-%dT%H')


def due(state,event,hour):
    if event!='schedule': return True
    return hour>state.get('cadence',{}).get('scheduled_hour','')


def record(state,event,hour):
    book=state.setdefault('cadence',dict(count=0))
    book['event']=event
    if event=='schedule':
        if not due(state,event,hour): raise ValueError('duplicate scheduled batch')
        book.update(scheduled_hour=hour,scheduled_run=state['evolution']['run'],count=book['count']+1)


def summary(book):
    if book['count']:
        link=f"[최근 예약 실행](https://github.com/hibi89/DECALCO-LOGICAL/actions/runs/{book['scheduled_run']})"
        msg=f"{link} · {book['scheduled_hour']}시 UTC · 예약 저장 누계 {book['count']}회"
    else:
        msg='예약으로 저장된 연구 없음'
    return ['',f"이번 실행 {book['event']} · {msg}",'']


if __name__=='__main__':
    state=json.loads((Path(sys.argv[1])/'state.json').read_text(encoding='utf8'))
    hour=slot(datetime.now(timezone.utc))
    ready=due(state,os.environ['GITHUB_EVENT_NAME'],hour)
    with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf8') as f:
        print('hour='+hour,file=f)
        print('ready='+str(ready).lower(),file=f)
    print('Start hour',hour,'ready',ready)
