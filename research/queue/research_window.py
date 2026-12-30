"""Tk control panel for bounded, resumable local experiments."""
import queue
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog
import make_questions
import try_rule

INK='#153936'
GREEN='#126352'
PAPER='#f4f3ee'


class Research:
    def __init__(self,parent):
        win=self.win=tk.Toplevel(parent)
        win.title('피터의 자율 연구')
        win.configure(bg=PAPER,padx=22,pady=18)
        win.geometry('780x620')
        win.minsize(670,460)
        win.protocol('WM_DELETE_WINDOW',self.close)
        self.events=queue.Queue()
        self.running=False
        self.halt=threading.Event()
        self.count=tk.StringVar(value='3')
        self.notice=tk.StringVar(value='준비 완료')
        self.folder=None
        self.payload=None
        tk.Label(win,text='자율 연구',font=('Malgun Gothic',17,'bold'),bg=PAPER,fg=INK).pack(anchor='w')
        tk.Label(win,text='합성 문제를 만들고, 지난 해법에서 연산을 꺼내 다음 문제에 씁니다.',
                 bg=PAPER,fg=INK).pack(anchor='w',pady=(5,15))
        row=tk.Frame(win,bg=PAPER)
        row.pack(fill='x')
        tk.Label(row,text='실행 횟수',bg=PAPER,fg=INK).pack(side='left')
        self.steps=tk.Spinbox(row,from_=1,to=100,textvariable=self.count,width=5)
        self.steps.pack(side='left',padx=8)
        def button(text,func,primary=False):
            b=tk.Button(row,text=text,command=func,relief='flat',padx=10,pady=6,
                        fg='white' if primary else INK,bg=GREEN if primary else 'white')
            b.pack(side='left',padx=4)
            return b
        self.new=button('새 연구',lambda:self.pick(False),True)
        self.again=button('이어서 연구',lambda:self.pick(True))
        self.cancel=button('회차 끝나면 중지',self.stop)
        self.cancel.config(state='disabled')
        tk.Label(win,textvariable=self.notice,bg=PAPER,fg=GREEN,anchor='w',justify='left',
                 wraplength=620).pack(fill='x',pady=12)
        self.output=tk.Text(win,wrap='word',relief='flat',padx=16,pady=13,bg=INK,fg='white',
                            font=('Malgun Gothic',11),height=10)
        self.output.pack(fill='both',expand=True)
        foot=tk.Frame(win,bg=PAPER,pady=6)
        foot.pack(fill='x')
        self.probe=tk.Button(foot,text='내 작업 검산',command=self.pick_test,bg='white',fg=INK,relief='flat',padx=10,pady=6)
        self.probe.pack(side='left')
        self.save=tk.Button(foot,text='검산 기록 저장',command=self.save_test,state='disabled',bg='white',relief='flat',padx=10,pady=6)
        self.save.pack(side='left',padx=6)
        tk.Label(foot,text='입력 예제  examples/tasks.json',bg=PAPER,fg=INK).pack(side='right')
        self.write('새 연구를 누르면 선택한 위치에 새 폴더를 만듭니다.\n\n'
                   '이어서 연구할 때는 번호 폴더들이 있는 상위 폴더를 선택하세요. 직전 실험을 다시 계산한 다음 이어갑니다.\n\n'
                   '한 번에 1~100회 실행합니다. 회차별 결과와 재생 기록은 이 PC에 저장합니다. 인터넷에 전송하지 않습니다.')

    def write(self,text):
        self.output.configure(state='normal')
        self.output.delete('1.0','end')
        self.output.insert('1.0',text)
        self.output.configure(state='disabled')

    def pick(self,continuing):
        if continuing:
            name=filedialog.askdirectory(parent=self.win,title='이전 연구 폴더 선택',mustexist=True)
        else:
            name=filedialog.asksaveasfilename(parent=self.win,title='새로 만들 연구 폴더 이름',initialfile='Decalco-Session')
        if name: self.start(Path(name),continuing)

    def pick_test(self):
        folder=self.folder
        if not folder:
            name=filedialog.askdirectory(parent=self.win,title='완료한 연구 폴더 선택',mustexist=True)
            if not name: return
            folder=Path(name)
        name=filedialog.askopenfilename(parent=self.win,title='작업 JSON 선택',initialdir=Path(__file__).parent/'examples')
        if name: self.start(folder,False,Path(name))

    def save_test(self):
        name=filedialog.asksaveasfilename(parent=self.win,title='검산 기록을 새 파일에 저장',defaultextension='.json')
        if not name: return
        try: try_rule.save(self.payload,Path(name))
        except OSError as e: self.notice.set(str(e))
        else: self.notice.set('검산 기록 저장 완료')

    def start(self,folder,continuing,source=None):
        if self.running: return
        try: n=int(self.count.get()) if source is None else 1
        except ValueError: n=0
        if not 1<=n<=100:
            self.notice.set('실행 횟수는 1~100 사이의 정수로 입력하세요.')
            return
        self.running=True
        self.payload=None
        self.halt.clear()
        for b in (self.new,self.again,self.steps,self.probe,self.save): b.config(state='disabled')
        self.cancel.config(state='normal' if source is None else 'disabled')
        self.notice.set('직전 회차 검산 중' if continuing else '실험 시작')
        self.write('한 회차가 완료되면 결과가 여기에 나타납니다.')
        if source: self.notice.set('직전 연산을 재생하고 입력과 대조하는 중')
        def progress(no,text): self.events.put(('step',no,text))
        def work():
            try:
                if source:
                    self.events.put(('tested',folder,try_rule.test(folder,source)))
                    return
                state=make_questions.run(folder,n,continuing,progress,self.halt)
                self.events.put(('done',make_questions.snapshot(state)['total'],folder))
            except Exception as e:
                self.events.put(('error',0,str(e)))
        threading.Thread(target=work,daemon=True).start()
        self.win.after(80,self.poll)

    def poll(self):
        try: kind,no,text=self.events.get_nowait()
        except queue.Empty:
            self.win.after(80,self.poll)
            return
        if kind=='step':
            self.write(text)
            self.notice.set(f'{no}회까지 저장됨 · '+('중지 중' if self.halt.is_set() else '실행 중'))
            self.win.after(80,self.poll)
            return
        self.running=False
        for b in (self.new,self.again,self.steps,self.probe): b.config(state='normal')
        self.cancel.config(state='disabled')
        if kind=='tested':
            self.folder=no
            self.payload=text
            self.notice.set('검산 완료 · '+str(self.folder))
            self.write(try_rule.describe(text))
            self.save.config(state='normal')
        elif kind=='error':
            self.notice.set('진행 보류 · 폴더와 기존 기록을 확인하세요.')
            self.write(text)
        else:
            self.folder=text
            self.notice.set(f'{no}회까지 저장됨 · {self.folder}')

    def stop(self):
        self.halt.set()
        self.cancel.config(state='disabled')
        self.notice.set('진행 중인 계산을 마친 뒤 멈춥니다.')

    def close(self):
        if self.running: self.stop()
        else: self.win.destroy()
