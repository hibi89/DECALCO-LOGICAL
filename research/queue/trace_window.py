"""Offline chronological trace lab."""
import json
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import trace_lab as lab

HERE=Path(__file__).resolve().parent
LABELS=('학습 선택','균등 추첨','자유 조합','교집합','합집합','혼잡 분기','단일 신호')
INK='#153936'
PAPER='#f4f3ee'


class Trace:
    def __init__(self,root):
        self.win=w=tk.Toplevel(root)
        w.title('DECALCO  /  내 요청 기록')
        w.geometry('840x640')
        w.minsize(730,590)
        w.configure(bg=PAPER)
        self.capacity=tk.StringVar(w,'8')
        self.fee=tk.StringVar(w,'1')
        self.notice=tk.StringVar(w,'예제는 공개 커밋 94개의 변경 목록입니다. 실제 문서 읽기 기록과 다릅니다.')
        self.detail=tk.StringVar(w,'실험이 끝나면 행을 선택해 판단 근거를 확인하세요.')
        self.ready=None
        self.busy=False
        self.mail=queue.Queue()
        tk.Label(w,text='내 요청 기록   /   시간 순서로 검증',bg=INK,fg='white',anchor='w',
                 font=('Malgun Gothic',15,'bold'),padx=22,pady=14).pack(fill='x')
        box=tk.Frame(w,bg=PAPER,padx=22,pady=12)
        box.pack(fill='both',expand=True)
        def label(**kw):
            tk.Label(box,bg=PAPER,fg=INK,justify='left',anchor='w',wraplength=675,**kw).pack(fill='x',pady=4)
        label(text='UTF-8 텍스트 한 줄에 문서 ID 하나를 입력하세요. 앞 절반에서 규칙을 찾고 나머지를 검증과 마지막 시험으로 나눕니다. 각 구간은 빈 보관함으로 시작합니다.')
        bar=tk.Frame(box,bg=PAPER)
        bar.pack(fill='x',pady=7)
        self.controls=[]
        for name,var in [('보관 칸',self.capacity),('추가 비용',self.fee)]:
            tk.Label(bar,text=name,bg=PAPER,fg=INK).pack(side='left')
            entry=ttk.Entry(bar,width=6,textvariable=var)
            entry.pack(side='left',padx=6)
            self.controls.append(entry)
            var.trace_add('write',self.clear)
        for name,action in [('번호 기록 재생',lambda:self.pick(True)),('공개 예제',lambda:self.start('sample')),('내 파일 열기',lambda:self.pick(False))]:
            button=ttk.Button(bar,text=name,command=action)
            button.pack(side='right',padx=3)
            self.controls.append(button)
        label(textvariable=self.notice)
        label(text='LRU 대비 순절감 횟수입니다. 세 구간 모두 양수인 규칙만 내보낼 수 있습니다.')
        keys=('method','unique','train','validation','test','result')
        self.table=ttk.Treeview(box,columns=keys,show='headings',height=7,selectmode='browse')
        for key,name in zip(keys,('방법','다른 행동 수','학습','검증','마지막 시험','판정')):
            self.table.column(key,width=100,anchor='center')
            self.table.heading(key,text=name)
        self.table.pack(fill='both',expand=True,pady=5)
        self.table.bind('<<TreeviewSelect>>',self.selected)
        footer=tk.Frame(box,bg=PAPER)
        footer.pack(side='bottom',fill='x',pady=6)
        self.tool=ttk.Button(footer,text='선택 규칙 저장',command=lambda:self.save(True),state='disabled')
        self.tool.pack(side='right')
        self.packet=ttk.Button(footer,text='번호 기록 저장',command=lambda:self.save(False),state='disabled')
        self.packet.pack(side='right',padx=6)
        self.proof=ttk.Button(footer,text='규칙과 반례',command=self.explain,state='disabled')
        self.proof.pack(side='right')
        tk.Label(footer,text='번호 기록에 반복 패턴이 남습니다.',fg=INK,bg=PAPER).pack(side='left')
        label(textvariable=self.detail)

    def clear(self,*args):
        if self.busy: return
        self.ready=None
        self.table.delete(*self.table.get_children())
        self.tool.configure(state='disabled')
        self.packet.configure(state='disabled')
        self.proof.configure(state='disabled')
        self.notice.set('설정을 확인하고 입력을 선택하세요.')
        self.detail.set('')

    def pick(self,replay):
        path=filedialog.askopenfilename(parent=self.win)
        if path: self.start('replay' if replay else 'text',Path(path))

    def start(self,mode,path=None):
        if self.busy: return
        self.clear()
        c,f=self.capacity.get(),self.fee.get()
        self.busy=True
        for control in self.controls: control.configure(state='disabled')
        self.notice.set('후보를 비교하고 별도 계산으로 대조하는 중입니다.')
        def work():
            try:
                if mode=='replay': result=lab.verify(json.loads(lab.read(path)))
                else:
                    g=(json.loads(lab.read(HERE/'examples/history.json')) if mode=='sample'
                       else lab.numbered(lab.read(path).splitlines()))
                    result=lab.research(g,int(c),int(f))
                self.mail.put(result)
            except Exception as exc: self.mail.put(exc)
        threading.Thread(target=work,daemon=True).start()
        self.win.after(60,self.finish)

    def finish(self):
        try: value=self.mail.get_nowait()
        except queue.Empty:
            self.win.after(60,self.finish)
            return
        for control in self.controls: control.configure(state='normal')
        if isinstance(value,Exception):
            self.busy=False
            self.notice.set('입력과 번호 기록, 보관 칸(1~32), 추가 비용(0~1000000)을 확인하세요.')
            return
        self.capacity.set(str(value['capacity']))
        self.fee.set(str(value['fee']))
        self.busy=False
        self.ready=value
        self.notice.set(f"요청 {value['lengths']}건 · LRU 읽기 {value['baseline']}회 · 학습 재생 {value['replays']}회")
        for k,name in zip(lab.METHODS,LABELS):
            r=value['rows'][k]
            self.table.insert('','end',iid=k,values=(name,r['unique'],r['train'],r['validation'],r['test'],
                                                    '연구 후보' if r['accepted'] else 'LRU 유지'))
        self.packet.configure(state='normal')
        self.proof.configure(state='normal')
        self.table.selection_set('learn')
        self.selected()

    def selected(self,*args):
        if not self.ready or not self.table.selection(): return
        r=self.ready['rows'][self.table.selection()[0]]
        self.tool.configure(state='normal' if r['accepted'] else 'disabled')
        self.detail.set(f"최종 적용 시 절감 {r['realized']}회 · 규칙 {r['rule']}")

    def explain(self):
        if not self.ready or not self.table.selection(): return
        from explain_rule import describe_rule
        from tkinter.scrolledtext import ScrolledText
        key=self.table.selection()[0]
        text=describe_rule(self.ready,key)
        win=tk.Toplevel(self.win)
        win.title('규칙과 반례  /  '+LABELS[lab.METHODS.index(key)])
        win.geometry('800x620')
        body=ScrolledText(win,wrap='word',padx=22,pady=18,bg=PAPER,fg=INK,
                          font=('Malgun Gothic',11),spacing3=7)
        body.pack(fill='both',expand=True)
        body.insert('1.0',text)
        body.configure(state='disabled')
        return win

    def save(self,tool):
        dest=filedialog.asksaveasfilename(parent=self.win,defaultextension='.py' if tool else '.json')
        if not dest: return
        try:
            if tool: lab.export(self.ready,self.table.selection()[0],Path(dest))
            else:
                with Path(dest).open('x',encoding='utf8') as f: json.dump(self.ready,f)
            self.notice.set('저장했습니다. 원본 파일은 변경하지 않았습니다.')
        except Exception as exc: messagebox.showerror('저장 실패',str(exc),parent=self.win)
