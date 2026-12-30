"""Offline desktop lab. Never sends or automatically saves the selected files."""
import json
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import webbrowser
import bench
from run_lab import samples

INK='#153936'
PAPER='#f4f3ee'
GREEN='#126352'
WHITE='#ffffff'
MUTED='#536d68'
TIPS={
    'cache':'문서 ID와 칸 수를 담은 JSON. 손해가 난 기록을 다음 탐색에 반영할 수 있습니다.',
    'order':'선행 순서를 지키며 같은 유형의 작업을 묶습니다. 비용 단위는 준비 횟수입니다.',
    'grid':'격자 방문 위치를 문서로 봅니다. 87번과 빈 격자를 비교하고 같은 경로에서 보관 규칙을 시험합니다.',
    'sequence':'정수 JSON 배열 두 개를 선택하세요. 압축한 뒤 모든 값이 복원되는지 확인합니다.',
    'table':'서로 다른 CSV 두 개를 선택하세요. 계산한 식으로 압축하고 원본 바이트를 확인합니다.',
    'formula':'두 CSV에 같은 이름의 정수 열이 필요합니다. 평가 행을 섞고 절반에서 보류 조건을 찾은 뒤 나머지로 검산합니다.'
}


class Studio:
    def __init__(self,root):
        self.root=root
        root.title('DECALCO–LOGICAL   /   피터의 실험실')
        root.geometry('1000x805')
        root.minsize(760,620)
        root.configure(bg=PAPER)
        root.option_add('*Font',('Malgun Gothic',10))
        self.report=None
        self.packet={}
        self.busy=False
        self.results=queue.Queue()
        self.domain='cache'
        self.files={}
        self.buttons=[]
        self.seed=tk.StringVar(value='87')
        self.fee=tk.StringVar(value='0')
        self.fee.trace_add('write',self.invalidate)
        self.seed.trace_add('write',self.invalidate)
        self.notice=tk.StringVar()
        self.help=tk.StringVar()
        header=tk.Frame(root,bg=INK,padx=24,pady=16)
        header.pack(fill='x')
        tk.Label(header,text='DECALCO  /  실험실',fg=WHITE,bg=INK,font=('Malgun Gothic',17,'bold')).pack(side='left')
        self.button(header,'격자 계산기',lambda:self.show('grid.html')).pack(side='right')
        self.button(header,'문서 재생실',lambda:self.show('cache.html')).pack(side='right',padx=8)
        self.button(header,'자율 연구',self.research,True).pack(side='right')
        self.button(header,'내 요청 기록',self.trace).pack(side='right',padx=6)
        panel=tk.Frame(root,bg=PAPER,padx=26,pady=16)
        panel.pack(fill='both',expand=True)
        self.panel=panel
        tabs=tk.Frame(panel,bg=PAPER)
        tabs.pack(fill='x')
        self.tabs={}
        for k,name in bench.LABELS.items():
            btn=self.button(tabs,name,lambda x=k:self.select(x))
            btn.pack(side='left',expand=True,fill='x',padx=2)
            self.tabs[k]=btn
        tk.Label(panel,textvariable=self.help,bg=PAPER,fg=MUTED,anchor='w',justify='left',
                 wraplength=700).pack(fill='x',pady=(10,7))
        self.paths={}
        for key,title in [('train','학습 파일'),('test','평가 파일'),('feedback','이전 손실 기록')]:
            row=tk.Frame(panel,bg=WHITE,padx=10,pady=3)
            row.pack(fill='x',pady=1)
            tk.Label(row,text=title,width=13,bg=WHITE,fg=INK,anchor='w').pack(side='left')
            self.paths[key]=tk.StringVar()
            b=self.button(row,'선택',lambda which=key:self.pick(which))
            b.pack(side='right')
            if key=='feedback': self.feedback=b
            tk.Label(row,textvariable=self.paths[key],anchor='w',width=30,bg=WHITE,fg=MUTED).pack(side='left',fill='x',expand=True)
        actions=tk.Frame(panel,bg=PAPER)
        actions.pack(fill='x',pady=10)
        self.go=self.button(actions,'실험 실행',self.run,primary=True)
        self.go.pack(side='right')
        self.button(actions,'예제로 복원',lambda:self.select(self.domain)).pack(side='right',padx=6)
        for title,var in [('시드',self.seed),('추가 비용',self.fee)]:
            tk.Label(actions,text=title,bg=PAPER,fg=INK).pack(side='left')
            entry=tk.Entry(actions,textvariable=var,width=9,relief='flat',bg=WHITE,fg=INK)
            entry.pack(side='left',ipady=6,padx=(5,14))
            self.buttons.append(entry)
            if var is self.fee: self.fee_entry=entry
            else: self.seed_entry=entry
        foot=tk.Frame(panel,bg=PAPER)
        foot.pack(side='bottom',fill='x',pady=(10,0))
        self.export=self.button(foot,'독립 도구 저장',self.save_rule,primary=True)
        self.export.pack(side='right')
        self.record=self.button(foot,'기록 저장',self.save_record)
        self.record.pack(side='right',padx=5)
        self.numbered=self.button(foot,'번호 검산 저장',self.save_numbered)
        self.numbered.pack(side='right')
        tk.Label(foot,text='기록 저장 시 원래 입력 포함',bg=PAPER,fg=MUTED,anchor='w').pack(side='left')
        tk.Label(panel,textvariable=self.notice,fg=GREEN,bg=PAPER,anchor='w',
                 font=('Malgun Gothic',12,'bold')).pack(fill='x',pady=3)
        self.text=tk.Text(panel,bg=INK,fg='#dbf6e4',padx=16,pady=14,wrap='word',
                          relief='flat',height=6,width=36,font=('Malgun Gothic',11))
        self.text.pack(fill='both',expand=True)
        self.select('cache')

    def button(self,parent,text,command,primary=False):
        b=tk.Button(parent,text=text,command=command,relief='flat',bg=GREEN if primary else WHITE,
                    padx=10,pady=6,fg=WHITE if primary else INK,activebackground='#c9e7dc',cursor='hand2')
        self.buttons.append(b)
        return b

    def trace(self):
        from trace_window import Trace
        return Trace(self.root)

    def research(self):
        from research_window import Research
        return Research(self.root)

    def show(self,name):
        webbrowser.open((bench.ROOT/name).as_uri())

    def write(self,text):
        self.text.config(state='normal')
        self.text.delete('1.0','end')
        self.text.insert('end',text)
        self.text.config(state='disabled')

    def refresh(self):
        for k,value in self.files.items():
            self.paths[k].set(value.name if value else '선택 안 함')
        for b in self.buttons: b.config(state='disabled' if self.busy else 'normal')
        if self.domain not in bench.forge.DOMAINS: self.feedback.config(state='disabled')
        if self.domain=='formula': self.fee_entry.config(state='disabled')
        if self.domain=='sequence': self.seed_entry.config(state='disabled')
        if not self.report: self.record.config(state='disabled')
        if not self.report or not self.packet: self.numbered.config(state='disabled')
        if not self.report or not self.report['score']['accepted']: self.export.config(state='disabled')

    def invalidate(self,*_):
        if self.busy: return
        self.report=None
        self.packet={}
        self.notice.set('입력 준비')
        self.write('기본 예제로 바로 실험할 수 있습니다.\n\n학습용과 평가용 자료를 따로 고른 뒤 실험 실행을 누르세요.\n비용은 읽기·준비 횟수 또는 바이트 단위의 정수입니다.\n\n결과는 자동 저장되지 않습니다.')
        self.refresh()

    def select(self,domain):
        self.domain=domain
        train,test=samples(domain)
        self.files=dict(train=train,test=test,feedback=None)
        self.help.set(TIPS[domain])
        for k,b in self.tabs.items():
            b.config(bg=INK if k==domain else WHITE,fg=WHITE if k==domain else INK)
        self.seed.set('87')
        self.fee.set('0')
        self.invalidate()

    def pick(self,k):
        path=filedialog.askopenfilename(initialdir=bench.ROOT/'examples')
        if path:
            self.files[k]=Path(path)
            self.invalidate()

    def run(self):
        if self.busy: return
        try:
            args=(self.domain,self.files['train'],self.files['test'],int(self.fee.get()),
                  int(self.seed.get()),self.files['feedback'])
        except ValueError:
            messagebox.showerror('입력 확인','비용과 시드는 정수로 넣어 주세요.')
            return
        self.busy=True
        self.report=None
        self.refresh()
        self.notice.set('후보 비교와 검산 중')
        self.write('계산 중입니다. 입력 파일을 수정하지 않습니다.')
        self.packet={}
        def work():
            try: self.results.put(bench.conduct(*args,packet=self.packet))
            except Exception as error: self.results.put(error)
        threading.Thread(target=work,daemon=True).start()
        self.root.after(80,self.finish)

    def finish(self):
        try: answer=self.results.get_nowait()
        except queue.Empty:
            self.root.after(80,self.finish)
            return
        self.busy=False
        if isinstance(answer,Exception):
            self.notice.set('입력과 형식을 확인하세요')
            self.write(str(answer))
        else:
            self.report=answer
            self.notice.set('비교 완료  ·  연구용 도구 저장 가능' if answer['score']['accepted'] else '비교 완료  ·  기존 방식 유지')
            self.write(bench.explain(answer))
        self.refresh()

    def save_numbered(self):
        if not self.packet: return
        messagebox.showinfo('번호 검산 저장','문서 이름은 번호로 바뀝니다. 학습·평가·이전 실패의 요청 순서와 반복 패턴이 남습니다. 외부로 보내기 전에 확인하세요.')
        dest=filedialog.asksaveasfilename(defaultextension='.json',initialfile='numbered.json')
        if not dest: return
        try:
            import receipt
            receipt.save(self.packet,dest)
            self.notice.set('번호 검산 저장 완료 · receipt.py로 재생할 수 있습니다.')
        except Exception as e: messagebox.showerror('저장 실패',str(e))

    def save_record(self):
        dest=filedialog.asksaveasfilename(defaultextension='.json',initialfile='experiment.json')
        if not dest:return
        try:
            with open(dest,'x',encoding='utf8') as f:json.dump(self.report,f,ensure_ascii=False)
            self.notice.set('기록 저장 완료')
        except Exception as e: messagebox.showerror('저장 실패',str(e))

    def save_rule(self):
        dest=filedialog.asksaveasfilename(defaultextension='.py',initialfile=self.domain+'_rule.py')
        if not dest:return
        try:
            bench.save(self.report,Path(dest))
            self.notice.set('독립 파이썬 파일 저장 완료')
        except Exception as e: messagebox.showerror('저장 실패',str(e))


if __name__=='__main__':
    root=tk.Tk()
    Studio(root)
    root.mainloop()
