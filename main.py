import tkinter as tk
from tkinter import ttk, messagebox
from database import BancoDeDados
from motor import MotorAlocacao


class AppController:
    def __init__(self, root):
        self.root = root
        self.root.title("Aloki - Sistema Institucional")
        self.root.geometry("1100x720")

        self.db = BancoDeDados()
        self.motor = MotorAlocacao(self.db)

        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview.Heading", font=("Arial", 10, "bold"))
        style.configure("TButton", font=("Arial", 10, "bold"))

        self.frame_atual = None
        self.abrir_login()

    def trocar_tela(self, nova_tela):
        if self.frame_atual:
            self.frame_atual.destroy()
        self.frame_atual = nova_tela
        self.frame_atual.pack(fill="both", expand=True)

    # ==========================================
    # LOGIN E REGISTRO (EXCLUSIVO ALUNOS)
    # ==========================================
    def abrir_login(self):
        frame = tk.Frame(self.root, bg="#F3F4F6")
        caixa = tk.Frame(frame, bg="white", padx=40, pady=35, relief="groove", bd=2)
        caixa.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(caixa, text="Aloki", font=("Arial", 20, "bold"), fg="#3B82F6", bg="white").pack(pady=(0, 5))
        tk.Label(caixa, text="Acesso ao Sistema Institucional", font=("Arial", 10), fg="#6B7280", bg="white").pack(pady=(0, 20))

        tk.Label(caixa, text="Usuário:", bg="white").pack(anchor="w")
        entry_usr = ttk.Entry(caixa, width=32)
        entry_usr.pack(pady=5)
        entry_usr.focus_set()

        tk.Label(caixa, text="Senha:", bg="white").pack(anchor="w")
        entry_pwd = ttk.Entry(caixa, width=32, show="*")
        entry_pwd.pack(pady=5)

        def tentar_login(event=None):
            user = self.db.autenticar_usuario(entry_usr.get().strip(), entry_pwd.get())
            if user:
                self.root.unbind('<Return>')
                self.abrir_dashboard(user[1], user[0])
            else:
                messagebox.showerror("Erro", "Usuário ou senha inválidos.")

        def ir_para_registro():
            self.root.unbind('<Return>')
            self.abrir_registro()

        tk.Button(caixa, text="Entrar", bg="#3B82F6", fg="white", font=("Arial", 10, "bold"),
                  command=tentar_login, relief="flat", pady=7).pack(fill="x", pady=(18, 10))

        tk.Button(caixa, text="É aluno e não tem conta? Cadastre-se", bg="white", fg="#2563EB",
                  font=("Arial", 9, "underline"), command=ir_para_registro, relief="flat", cursor="hand2").pack()

        self.root.bind('<Return>', tentar_login)
        self.trocar_tela(frame)

    def abrir_registro(self):
        frame = tk.Frame(self.root, bg="#F3F4F6")
        caixa = tk.Frame(frame, bg="white", padx=40, pady=30, relief="groove", bd=2)
        caixa.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(caixa, text="Cadastro de Aluno", font=("Arial", 16, "bold"), fg="#1F2937", bg="white").pack(pady=(0, 5))
        tk.Label(caixa, text="Acesso exclusivo para estudantes.\nProfessores são cadastrados pela coordenação.",
                 font=("Arial", 9), fg="#6B7280", bg="white").pack(pady=(0, 15))

        tk.Label(caixa, text="Nome:", bg="white").pack(anchor="w")
        ent_nome = ttk.Entry(caixa, width=32)
        ent_nome.pack(pady=4)
        ent_nome.focus_set()

        tk.Label(caixa, text="Sobrenome:", bg="white").pack(anchor="w")
        ent_sobrenome = ttk.Entry(caixa, width=32)
        ent_sobrenome.pack(pady=4)

        tk.Label(caixa, text="Usuário:", bg="white").pack(anchor="w")
        ent_usuario = ttk.Entry(caixa, width=32)
        ent_usuario.pack(pady=4)

        tk.Label(caixa, text="Senha:", bg="white").pack(anchor="w")
        ent_senha = ttk.Entry(caixa, width=32, show="*")
        ent_senha.pack(pady=4)

        def confirmar_registro(event=None):
            nome = ent_nome.get().strip()
            sobrenome = ent_sobrenome.get().strip()
            usuario = ent_usuario.get().strip()
            senha = ent_senha.get().strip()

            if not (nome and sobrenome and usuario and senha):
                messagebox.showwarning("Aviso", "Preencha Nome, Sobrenome, Usuário e Senha.")
                return

            ok, msg = self.db.registrar_aluno(nome, sobrenome, usuario, senha)
            if ok:
                messagebox.showinfo("Sucesso", msg)
                self.root.unbind('<Return>')
                self.abrir_login()
            else:
                messagebox.showerror("Erro", msg)

        def voltar_login():
            self.root.unbind('<Return>')
            self.abrir_login()

        tk.Button(caixa, text="Criar Conta", bg="#10B981", fg="white", font=("Arial", 10, "bold"),
                  command=confirmar_registro, relief="flat", pady=7).pack(fill="x", pady=(15, 8))

        tk.Button(caixa, text="Voltar para o Login", bg="#E5E7EB", fg="#374151", font=("Arial", 9, "bold"),
                  command=voltar_login, relief="flat", pady=5).pack(fill="x")

        self.root.bind('<Return>', confirmar_registro)
        self.trocar_tela(frame)

    # ==========================================
    # DASHBOARD POR PERFIL
    # ==========================================
    def abrir_dashboard(self, perfil, user_id):
        frame = tk.Frame(self.root, bg="#F3F4F6")
        sidebar = tk.Frame(frame, bg="#FFFFFF", width=230)
        sidebar.pack(side="left", fill="y")

        tk.Label(sidebar, text="ALOKI", font=("Arial", 15, "bold"), bg="#FFFFFF", fg="#1E3A8A").pack(pady=(20, 2))
        tk.Label(sidebar, text=f"Perfil: {perfil}", font=("Arial", 10, "bold"), bg="#FFFFFF", fg="#3B82F6").pack(pady=(0, 20))

        self.content = tk.Frame(frame, bg="#F3F4F6")
        self.content.pack(side="right", fill="both", expand=True)

        if perfil == "Coordenador":
            self.add_menu_btn(sidebar, "Configurar Horários", self.tela_horarios)
            self.add_menu_btn(sidebar, "Gerenciar Recursos", self.tela_recursos)
            self.add_menu_btn(sidebar, "Gerenciar Salas", self.tela_salas)
            self.add_menu_btn(sidebar, "Gerenciar Professores", self.tela_professores)
            self.add_menu_btn(sidebar, "Gerenciar Disciplinas", self.tela_disciplinas)
            self.add_menu_btn(sidebar, "Gerenciar Turmas", self.tela_turmas)
            self.add_menu_btn(sidebar, "Gerar Grade (Rascunho)", self.tela_gerar_rascunho)
            self.add_menu_btn(sidebar, "Consultar Grade Oficial", self.tela_consultar_oficial)
            self.add_menu_btn(sidebar, "Gerenciar Alunos", self.tela_alunos)
            self.add_menu_btn(sidebar, "Matrículas", self.tela_matriculas)
        elif perfil == "Professor":
            prof_id = self.db.obter_prof_id_por_usuario(user_id)
            self.add_menu_btn(sidebar, "Minha Disponibilidade", lambda: self.tela_disponibilidade_prof(prof_id))
            self.add_menu_btn(sidebar, "Consultar Minhas Aulas", lambda: self.tela_consultar_oficial(filtro_prof=prof_id))
        elif perfil == "Aluno":
            aluno_id = self.db.obter_aluno_id_por_usuario(user_id)
            self.add_menu_btn(sidebar, "Minhas Disciplinas", lambda: self.tela_consultar_oficial(filtro_aluno=aluno_id))
            self.add_menu_btn(sidebar, "Consultar Grade Geral", self.tela_consultar_oficial)

        self.add_menu_btn(sidebar, "Sair", self.abrir_login)
        self.trocar_tela(frame)
        tk.Label(self.content, text=f"Bem-vindo ao Aloki ({perfil})", font=("Arial", 16, "bold"),
                 fg="#1F2937", bg="#F3F4F6").pack(pady=50)

    def add_menu_btn(self, parent, text, command):
        tk.Button(parent, text=text, command=command, bg="#FFFFFF", fg="#1F2937",
                  relief="flat", anchor="w", padx=20, pady=6, font=("Arial", 10)).pack(fill="x", pady=1)

    def limpar_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    # ==========================================
    # TELAS DO COORDENADOR (SEM IDs VISÍVEIS)
    # ==========================================
    def tela_horarios(self):
        self.limpar_content()
        tk.Label(self.content, text="Calendário Acadêmico (Horários)", font=("Arial", 16, "bold"), bg="#F3F4F6").pack(pady=10)

        f = tk.Frame(self.content, bg="white", padx=20, pady=20)
        f.pack(fill="x", padx=20)

        tk.Label(f, text="Dia:", bg="white").grid(row=0, column=0)
        cb_dia = ttk.Combobox(f, values=["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira"], state="readonly")
        cb_dia.grid(row=0, column=1, padx=5)

        tk.Label(f, text="Início:", bg="white").grid(row=0, column=2)
        ent_ini = ttk.Entry(f, width=10)
        ent_ini.grid(row=0, column=3, padx=5)

        tk.Label(f, text="Fim:", bg="white").grid(row=0, column=4)
        ent_fim = ttk.Entry(f, width=10)
        ent_fim.grid(row=0, column=5, padx=5)

        id_em_edicao = tk.IntVar(value=0)

        tv = ttk.Treeview(self.content, columns=("ID", "Dia da Semana", "Início", "Fim"), show="headings")
        tv["displaycolumns"] = ("Dia da Semana", "Início", "Fim")
        for col in tv["displaycolumns"]:
            tv.heading(col, text=col)
        tv.pack(fill="both", expand=True, padx=20, pady=10)

        def recarregar():
            for i in tv.get_children():
                tv.delete(i)
            for row in self.db.listar_horarios():
                tv.insert("", "end", values=row)
            cb_dia.set('')
            ent_ini.delete(0, tk.END)
            ent_fim.delete(0, tk.END)
            id_em_edicao.set(0)

        def salvar():
            d, i, fim = cb_dia.get(), ent_ini.get().strip(), ent_fim.get().strip()
            if d and i and fim:
                self.db.salvar_horario(d, i, fim, id_em_edicao.get())
                recarregar()

        def editar():
            sel = tv.focus()
            if not sel:
                return
            v = tv.item(sel, "values")
            id_em_edicao.set(int(v[0]))
            cb_dia.set(v[1])
            ent_ini.delete(0, tk.END)
            ent_ini.insert(0, v[2])
            ent_fim.delete(0, tk.END)
            ent_fim.insert(0, v[3])

        def excluir():
            sel = tv.focus()
            if not sel:
                return
            if messagebox.askyesno("Confirmar", "Deseja excluir este horário?"):
                ok, msg = self.db.excluir_horario(int(tv.item(sel, "values")[0]))
                if not ok:
                    messagebox.showerror("Erro", msg)
                recarregar()

        fb = tk.Frame(f, bg="white")
        fb.grid(row=0, column=6, padx=15)
        tk.Button(fb, text="Gravar", command=salvar, bg="#10B981", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        tk.Button(fb, text="Editar", command=editar, bg="#3B82F6", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        tk.Button(fb, text="Apagar", command=excluir, bg="#EF4444", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        recarregar()

    def tela_recursos(self):
        self.limpar_content()
        tk.Label(self.content, text="Gestão de Recursos Físicos", font=("Arial", 16, "bold"), bg="#F3F4F6").pack(pady=10)

        f = tk.Frame(self.content, bg="white", padx=20, pady=20)
        f.pack(fill="x", padx=20)

        tk.Label(f, text="Nome do Recurso:", bg="white").grid(row=0, column=0)
        ent_nome = ttk.Entry(f, width=40)
        ent_nome.grid(row=0, column=1, padx=5)
        id_em_edicao = tk.IntVar(value=0)

        tv = ttk.Treeview(self.content, columns=("ID", "Recurso", "Salas que Possuem", "Disciplinas que Exigem"), show="headings")
        tv["displaycolumns"] = ("Recurso", "Salas que Possuem", "Disciplinas que Exigem")
        for col in tv["displaycolumns"]:
            tv.heading(col, text=col)
        tv.pack(fill="both", expand=True, padx=20, pady=10)

        def recarregar():
            for i in tv.get_children():
                tv.delete(i)
            for row in self.db.listar_recursos_detalhado():
                tv.insert("", "end", values=row)
            ent_nome.delete(0, tk.END)
            id_em_edicao.set(0)

        def salvar():
            if ent_nome.get().strip():
                self.db.salvar_recurso(ent_nome.get().strip(), id_em_edicao.get())
                recarregar()

        def editar():
            sel = tv.focus()
            if not sel:
                return
            v = tv.item(sel, "values")
            id_em_edicao.set(int(v[0]))
            ent_nome.delete(0, tk.END)
            ent_nome.insert(0, v[1])

        def excluir():
            sel = tv.focus()
            if not sel:
                return
            if messagebox.askyesno("Confirmar", "Deseja excluir este recurso?"):
                self.db.excluir_recurso(int(tv.item(sel, "values")[0]))
                recarregar()

        fb = tk.Frame(f, bg="white")
        fb.grid(row=0, column=2, padx=15)
        tk.Button(fb, text="Gravar", command=salvar, bg="#10B981", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        tk.Button(fb, text="Editar", command=editar, bg="#3B82F6", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        tk.Button(fb, text="Apagar", command=excluir, bg="#EF4444", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        recarregar()

    def tela_salas(self):
        self.limpar_content()
        tk.Label(self.content, text="Gestão de Salas, Capacidade e Recursos", font=("Arial", 16, "bold"), bg="#F3F4F6").pack(pady=10)

        f = tk.Frame(self.content, bg="white", padx=20, pady=20)
        f.pack(fill="x", padx=20)

        tk.Label(f, text="Número / Sala:", bg="white").grid(row=0, column=0, sticky="n", pady=5)
        ent_num = ttk.Entry(f, width=16)
        ent_num.grid(row=0, column=1, padx=5, sticky="n", pady=5)

        tk.Label(f, text="Capacidade:", bg="white").grid(row=0, column=2, sticky="n", pady=5)
        ent_cap = ttk.Entry(f, width=10)
        ent_cap.grid(row=0, column=3, padx=5, sticky="n", pady=5)

        tk.Label(f, text="Recursos Disponíveis\n(Ctrl p/ vários):", bg="white").grid(row=0, column=4, sticky="n", pady=5)
        f_list = tk.Frame(f)
        f_list.grid(row=0, column=5, padx=5)
        scroll = tk.Scrollbar(f_list)
        scroll.pack(side="right", fill="y")
        list_rec = tk.Listbox(f_list, selectmode=tk.MULTIPLE, yscrollcommand=scroll.set, height=4, exportselection=False)
        list_rec.pack(side="left")
        scroll.config(command=list_rec.yview)

        id_em_edicao = tk.IntVar(value=0)
        recursos_map = {}

        tv = ttk.Treeview(
            self.content,
            columns=("ID", "Sala", "Capacidade", "Recursos Disponibilizados", "Disciplinas Compatíveis"),
            show="headings"
        )
        tv["displaycolumns"] = ("Sala", "Capacidade", "Recursos Disponibilizados", "Disciplinas Compatíveis")
        for col in tv["displaycolumns"]:
            tv.heading(col, text=col)
        tv.column("Sala", width=110)
        tv.column("Capacidade", width=110)
        tv.column("Recursos Disponibilizados", width=260)
        tv.column("Disciplinas Compatíveis", width=320)
        tv.pack(fill="both", expand=True, padx=20, pady=10)

        def carregar_listbox():
            list_rec.delete(0, tk.END)
            recursos_map.clear()
            for idx, row in enumerate(self.db.listar_recursos()):
                list_rec.insert(tk.END, row[1])
                recursos_map[idx] = row[0]

        def recarregar():
            for i in tv.get_children():
                tv.delete(i)