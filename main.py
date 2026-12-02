import tkinter as tk
from tkinter import ttk, messagebox
from database import BancoDeDados
from motor import MotorAlocacao


def rotulos_unicos(pares):
    """Monta {rótulo: id} numerando rótulos repetidos para nenhum item sumir da lista."""
    mapa = {}
    for item_id, texto in sorted(pares):
        rotulo, n = texto, 2
        while rotulo in mapa:
            rotulo = f"{texto} ({n})"
            n += 1
        mapa[rotulo] = item_id
    return mapa


class AppController:
    def __init__(self, root):
        self.root = root
        self.root.title("Aloki - Sistema Institucional")
        self.root.geometry("1120x720")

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
        self.motor.limpar_rascunho()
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
        nome_usuario = self.db.obter_nome_usuario(user_id)
        tk.Label(sidebar, text=f"Usuário: {nome_usuario}", font=("Arial", 10, "bold"),
                 bg="#FFFFFF", fg="#3B82F6", wraplength=200).pack(pady=(0, 20)) 

        self.content = tk.Frame(frame, bg="#F3F4F6")
        self.content.pack(side="right", fill="both", expand=True)

        aluno_id = None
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
            self.add_menu_btn(sidebar, "Minhas Disciplinas", lambda: self.tela_grade_aluno(aluno_id))

        self.add_menu_btn(sidebar, "Sair", self.abrir_login)
        self.trocar_tela(frame)

        if perfil == "Aluno" and aluno_id is not None:
            self.tela_grade_aluno(aluno_id)
        else:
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
                ok, msg = self.db.salvar_horario(d, i, fim, id_em_edicao.get())
                if ok:
                    recarregar()
                else:
                    messagebox.showerror("Erro", msg)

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
            for row in self.db.listar_salas_detalhado():
                tv.insert("", "end", values=row)
            ent_num.delete(0, tk.END)
            ent_cap.delete(0, tk.END)
            list_rec.selection_clear(0, tk.END)
            id_em_edicao.set(0)

        def salvar():
            try:
                n = ent_num.get().strip()
                cap = int(ent_cap.get())
                if not n:
                    messagebox.showwarning("Aviso", "Informe o número ou nome da sala.")
                    return
                ids_rec = [recursos_map[idx] for idx in list_rec.curselection()]
                ok, msg = self.db.salvar_sala(n, cap, ids_rec, id_em_edicao.get())
                if ok:
                    recarregar()
                else:
                    messagebox.showerror("Erro", msg)
            except ValueError:
                messagebox.showerror("Erro", "A capacidade deve ser numérica.")

        def editar():
            sel = tv.focus()
            if not sel:
                return
            v = tv.item(sel, "values")
            id_sala = int(v[0])
            id_em_edicao.set(id_sala)
            ent_num.delete(0, tk.END)
            ent_num.insert(0, v[1])
            ent_cap.delete(0, tk.END)
            ent_cap.insert(0, v[2].replace(" alunos", ""))
            list_rec.selection_clear(0, tk.END)
            recs_atuais = self.db.listar_recursos_sala(id_sala)
            for idx, id_r in recursos_map.items():
                if id_r in recs_atuais:
                    list_rec.selection_set(idx)

        def excluir():
            sel = tv.focus()
            if not sel:
                return
            if messagebox.askyesno("Confirmar", "Deseja excluir esta sala?"):
                ok, msg = self.db.excluir_sala(int(tv.item(sel, "values")[0]))
                if not ok:
                    messagebox.showerror("Erro", msg)
                recarregar()

        fb = tk.Frame(f, bg="white")
        fb.grid(row=0, column=6, padx=15, sticky="n", pady=5)
        tk.Button(fb, text="Gravar", command=salvar, bg="#10B981", fg="white", relief="flat", width=8).pack(pady=2)
        tk.Button(fb, text="Editar", command=editar, bg="#3B82F6", fg="white", relief="flat", width=8).pack(pady=2)
        tk.Button(fb, text="Apagar", command=excluir, bg="#EF4444", fg="white", relief="flat", width=8).pack(pady=2)

        carregar_listbox()
        recarregar()

    def tela_professores(self):
        self.limpar_content()
        tk.Label(self.content, text="Gestão de Professores (Cadastro Exclusivo Coordenação)",
                 font=("Arial", 16, "bold"), bg="#F3F4F6").pack(pady=10)

        f = tk.Frame(self.content, bg="white", padx=20, pady=20)
        f.pack(fill="x", padx=20)

        tk.Label(f, text="Nome:", bg="white").grid(row=0, column=0, pady=4, sticky="e")
        ent_nome = ttk.Entry(f, width=22)
        ent_nome.grid(row=0, column=1, padx=5, pady=4)

        tk.Label(f, text="Sobrenome:", bg="white").grid(row=0, column=2, pady=4, sticky="e")
        ent_sobrenome = ttk.Entry(f, width=22)
        ent_sobrenome.grid(row=0, column=3, padx=5, pady=4)

        tk.Label(f, text="Usuário:", bg="white").grid(row=1, column=0, pady=4, sticky="e")
        ent_usuario = ttk.Entry(f, width=22)
        ent_usuario.grid(row=1, column=1, padx=5, pady=4)

        tk.Label(f, text="Senha:", bg="white").grid(row=1, column=2, pady=4, sticky="e")
        ent_senha = ttk.Entry(f, width=22, show="*")
        ent_senha.grid(row=1, column=3, padx=5, pady=4)

        id_em_edicao = tk.IntVar(value=0)
        dados_profs_cache = {}

        tv = ttk.Treeview(
            self.content,
            columns=("ID", "Professor", "Usuário", "Turmas Ministradas"),
            show="headings"
        )
        tv["displaycolumns"] = ("Professor", "Usuário", "Turmas Ministradas")
        for col in tv["displaycolumns"]:
            tv.heading(col, text=col)
        tv.pack(fill="both", expand=True, padx=20, pady=10)

        def recarregar():
            for i in tv.get_children():
                tv.delete(i)
            dados_profs_cache.clear()
            for p in self.db.listar_professores():
                dados_profs_cache[p[0]] = p
            for row in self.db.listar_professores_detalhado():
                tv.insert("", "end", values=row)
            ent_nome.delete(0, tk.END)
            ent_sobrenome.delete(0, tk.END)
            ent_usuario.delete(0, tk.END)
            ent_senha.delete(0, tk.END)
            id_em_edicao.set(0)

        def salvar():
            nome = ent_nome.get().strip()
            sobrenome = ent_sobrenome.get().strip()
            usuario = ent_usuario.get().strip()
            senha = ent_senha.get().strip()
            if not (nome and sobrenome and usuario and senha):
                messagebox.showwarning("Aviso", "Preencha Nome, Sobrenome, Usuário e Senha.")
                return
            ok, msg = self.db.salvar_professor(nome, sobrenome, usuario, senha, id_em_edicao.get())
            if not ok:
                messagebox.showerror("Erro", msg)
            recarregar()

        def editar():
            sel = tv.focus()
            if not sel:
                return
            id_prof = int(tv.item(sel, "values")[0])
            p = dados_profs_cache.get(id_prof)
            if not p:
                return
            id_em_edicao.set(id_prof)
            ent_nome.delete(0, tk.END); ent_nome.insert(0, p[1])
            ent_sobrenome.delete(0, tk.END); ent_sobrenome.insert(0, p[2])
            ent_usuario.delete(0, tk.END); ent_usuario.insert(0, p[3])
            ent_senha.delete(0, tk.END); ent_senha.insert(0, p[4])

        def excluir():
            sel = tv.focus()
            if not sel:
                return
            if messagebox.askyesno("Confirmar", "Deseja excluir este professor e o acesso dele?"):
                ok, msg = self.db.excluir_professor(int(tv.item(sel, "values")[0]))
                if not ok:
                    messagebox.showerror("Erro", msg)
                recarregar()

        fb = tk.Frame(f, bg="white")
        fb.grid(row=0, column=4, rowspan=2, padx=15)
        tk.Button(fb, text="Gravar", command=salvar, bg="#10B981", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        tk.Button(fb, text="Editar", command=editar, bg="#3B82F6", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        tk.Button(fb, text="Apagar", command=excluir, bg="#EF4444", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        recarregar()

    def tela_disciplinas(self):
        self.limpar_content()
        tk.Label(self.content, text="Gestão de Disciplinas, Créditos e Recursos", font=("Arial", 16, "bold"), bg="#F3F4F6").pack(pady=10)

        f = tk.Frame(self.content, bg="white", padx=20, pady=20)
        f.pack(fill="x", padx=20)

        tk.Label(f, text="Disciplina:", bg="white").grid(row=0, column=0, sticky="n", pady=5)
        ent_nome = ttk.Entry(f, width=25)
        ent_nome.grid(row=0, column=1, padx=5, sticky="n", pady=5)

        tk.Label(f, text="Créditos\n(aulas/sem):", bg="white").grid(row=0, column=2, sticky="n", pady=5)
        cb_cred = ttk.Combobox(f, values=["1", "2", "3", "4", "5", "6"], width=6)
        cb_cred.set("4")
        cb_cred.grid(row=0, column=3, padx=5, sticky="n", pady=5)

        tk.Label(f, text="Recursos Exigidos\n(Ctrl p/ vários):", bg="white").grid(row=0, column=4, sticky="n", pady=5)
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
            columns=("ID", "Disciplina", "Créditos", "Recursos Exigidos", "Salas Compatíveis"),
            show="headings"
        )
        tv["displaycolumns"] = ("Disciplina", "Créditos", "Recursos Exigidos", "Salas Compatíveis")
        for col in tv["displaycolumns"]:
            tv.heading(col, text=col)
        tv.column("Disciplina", width=200)
        tv.column("Créditos", width=95)
        tv.column("Recursos Exigidos", width=230)
        tv.column("Salas Compatíveis", width=260)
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
            for row in self.db.listar_disciplinas_detalhado():
                tv.insert("", "end", values=row)
            ent_nome.delete(0, tk.END)
            cb_cred.set("4")
            list_rec.selection_clear(0, tk.END)
            id_em_edicao.set(0)

        def salvar():
            n = ent_nome.get().strip()
            if not n:
                messagebox.showwarning("Aviso", "Informe o nome da disciplina.")
                return
            try:
                cred = int(cb_cred.get())
                if cred < 1:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Erro", "Os créditos devem ser um número inteiro maior que zero.")
                return
            ids_rec = [recursos_map[idx] for idx in list_rec.curselection()]
            self.db.salvar_disciplina(n, cred, ids_rec, id_em_edicao.get())
            recarregar()

        def editar():
            sel = tv.focus()
            if not sel:
                return
            v = tv.item(sel, "values")
            id_disc = int(v[0])
            id_em_edicao.set(id_disc)
            ent_nome.delete(0, tk.END)
            ent_nome.insert(0, v[1])
            cb_cred.set(v[2].replace(" créditos", ""))
            list_rec.selection_clear(0, tk.END)
            recs_atuais = self.db.listar_recursos_disciplina(id_disc)
            for idx, id_r in recursos_map.items():
                if id_r in recs_atuais:
                    list_rec.selection_set(idx)

        def excluir():
            sel = tv.focus()
            if not sel:
                return
            if messagebox.askyesno("Confirmar", "Deseja excluir esta disciplina?"):
                ok, msg = self.db.excluir_disciplina(int(tv.item(sel, "values")[0]))
                if not ok:
                    messagebox.showerror("Erro", msg)
                recarregar()

        fb = tk.Frame(f, bg="white")
        fb.grid(row=0, column=6, padx=15, sticky="n", pady=5)
        tk.Button(fb, text="Gravar", command=salvar, bg="#10B981", fg="white", relief="flat", width=8).pack(pady=2)
        tk.Button(fb, text="Editar", command=editar, bg="#3B82F6", fg="white", relief="flat", width=8).pack(pady=2)
        tk.Button(fb, text="Apagar", command=excluir, bg="#EF4444", fg="white", relief="flat", width=8).pack(pady=2)

        carregar_listbox()
        recarregar()

    def tela_turmas(self):
        self.limpar_content()
        tk.Label(self.content, text="Gestão de Turmas", font=("Arial", 16, "bold"), bg="#F3F4F6").pack(pady=10)

        f = tk.Frame(self.content, bg="white", padx=20, pady=20)
        f.pack(fill="x", padx=20)

        tk.Label(f, text="Disciplina:", bg="white").grid(row=0, column=0)
        cb_disc = ttk.Combobox(f, width=22, state="readonly")
        cb_disc.grid(row=0, column=1, padx=5)

        tk.Label(f, text="Qtd. Alunos:", bg="white").grid(row=0, column=2)
        ent_alu = ttk.Entry(f, width=10)
        ent_alu.grid(row=0, column=3, padx=5)

        tk.Label(f, text="Professor:", bg="white").grid(row=0, column=4)
        cb_prof = ttk.Combobox(f, width=24, state="readonly")
        cb_prof.grid(row=0, column=5, padx=5)

        id_em_edicao = tk.IntVar(value=0)
        mapa_disc, mapa_prof = {}, {}

        tv = ttk.Treeview(
            self.content,
            columns=("ID", "Disciplina", "Carga Horária", "Vagas", "Professor", "Recursos Exigidos"),
            show="headings"
        )
        tv["displaycolumns"] = ("Disciplina", "Carga Horária", "Vagas", "Professor", "Recursos Exigidos")
        for col in tv["displaycolumns"]:
            tv.heading(col, text=col)
        tv.pack(fill="both", expand=True, padx=20, pady=10)

        def carregar_combos():
            mapa_disc.clear()
            mapa_disc.update(rotulos_unicos((d[0], d[1]) for d in self.db.listar_disciplinas()))
            cb_disc['values'] = list(mapa_disc.keys())

            mapa_prof.clear()
            mapa_prof.update(rotulos_unicos((p[0], f"{p[1]} {p[2]}") for p in self.db.listar_professores()))
            cb_prof['values'] = list(mapa_prof.keys())

        def recarregar():
            for i in tv.get_children():
                tv.delete(i)
            for row in self.db.listar_turmas_detalhado():
                tv.insert("", "end", values=row)
            cb_disc.set('')
            ent_alu.delete(0, tk.END)
            cb_prof.set('')
            id_em_edicao.set(0)

        def salvar():
            try:
                ok, msg = self.db.salvar_turma(mapa_disc[cb_disc.get()], int(ent_alu.get()), mapa_prof[cb_prof.get()], id_em_edicao.get())
                if ok:
                    recarregar()
                else:
                    messagebox.showerror("Erro", msg)
            except (ValueError, KeyError):
                messagebox.showerror("Erro", "Preencha todos os campos corretamente.")

        def editar():
            sel = tv.focus()
            if not sel:
                return
            v = tv.item(sel, "values")
            id_em_edicao.set(int(v[0]))
            id_disc, id_prof = self.db.obter_vinculos_turma(int(v[0]))
            cb_disc.set(next((r for r, i in mapa_disc.items() if i == id_disc), ''))
            ent_alu.delete(0, tk.END)
            ent_alu.insert(0, v[3].replace(" vagas", ""))
            cb_prof.set(next((r for r, i in mapa_prof.items() if i == id_prof), ''))

        def excluir():
            sel = tv.focus()
            if not sel:
                return
            if messagebox.askyesno("Confirmar", "Deseja excluir esta turma?"):
                ok, msg = self.db.excluir_turma(int(tv.item(sel, "values")[0]))
                if not ok:
                    messagebox.showerror("Erro", msg)
                recarregar()

        fb = tk.Frame(f, bg="white")
        fb.grid(row=0, column=6, padx=15)
        tk.Button(fb, text="Gravar", command=salvar, bg="#10B981", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        tk.Button(fb, text="Editar", command=editar, bg="#3B82F6", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        tk.Button(fb, text="Apagar", command=excluir, bg="#EF4444", fg="white", relief="flat", width=8).pack(side="left", padx=2)

        carregar_combos()
        recarregar()

    def tela_alunos(self):
        self.limpar_content()
        tk.Label(self.content, text="Gestão de Alunos", font=("Arial", 16, "bold"), bg="#F3F4F6").pack(pady=10)

        f = tk.Frame(self.content, bg="white", padx=20, pady=20)
        f.pack(fill="x", padx=20)

        tk.Label(f, text="Nome:", bg="white").grid(row=0, column=0, pady=4, sticky="e")
        ent_nome = ttk.Entry(f, width=20)
        ent_nome.grid(row=0, column=1, padx=5, pady=4)

        tk.Label(f, text="Sobrenome:", bg="white").grid(row=0, column=2, pady=4, sticky="e")
        ent_sobrenome = ttk.Entry(f, width=20)
        ent_sobrenome.grid(row=0, column=3, padx=5, pady=4)

        tk.Label(f, text="Matrícula (opc.):", bg="white").grid(row=0, column=4, pady=4, sticky="e")
        ent_mat = ttk.Entry(f, width=14)
        ent_mat.grid(row=0, column=5, padx=5, pady=4)

        tk.Label(f, text="Usuário:", bg="white").grid(row=1, column=0, pady=4, sticky="e")
        ent_usuario = ttk.Entry(f, width=20)
        ent_usuario.grid(row=1, column=1, padx=5, pady=4)

        tk.Label(f, text="Senha:", bg="white").grid(row=1, column=2, pady=4, sticky="e")
        ent_senha = ttk.Entry(f, width=20, show="*")
        ent_senha.grid(row=1, column=3, padx=5, pady=4)

        id_em_edicao = tk.IntVar(value=0)
        dados_alunos_cache = {}

        tv = ttk.Treeview(
            self.content,
            columns=("ID", "Matrícula", "Aluno", "Usuário", "Disciplinas Matriculadas"),
            show="headings"
        )
        tv["displaycolumns"] = ("Matrícula", "Aluno", "Usuário", "Disciplinas Matriculadas")
        for col in tv["displaycolumns"]:
            tv.heading(col, text=col)
        tv.pack(fill="both", expand=True, padx=20, pady=10)

        def recarregar():
            for i in tv.get_children():
                tv.delete(i)
            dados_alunos_cache.clear()
            for a in self.db.listar_alunos():
                dados_alunos_cache[a[0]] = a
            for row in self.db.listar_alunos_detalhado():
                tv.insert("", "end", values=row)
            ent_mat.delete(0, tk.END)
            ent_nome.delete(0, tk.END)
            ent_sobrenome.delete(0, tk.END)
            ent_usuario.delete(0, tk.END)
            ent_senha.delete(0, tk.END)
            id_em_edicao.set(0)

        def salvar():
            mat = ent_mat.get().strip()
            nome = ent_nome.get().strip()
            sobrenome = ent_sobrenome.get().strip()
            usuario = ent_usuario.get().strip()
            senha = ent_senha.get().strip()
            if not (nome and sobrenome and usuario and senha):
                messagebox.showwarning("Aviso", "Preencha Nome, Sobrenome, Usuário e Senha.")
                return
            ok, msg = self.db.salvar_aluno(mat, nome, sobrenome, usuario, senha, id_em_edicao.get())
            if not ok:
                messagebox.showerror("Erro", msg)
            recarregar()

        def editar():
            sel = tv.focus()
            if not sel:
                return
            id_aluno = int(tv.item(sel, "values")[0])
            a = dados_alunos_cache.get(id_aluno)
            if not a:
                return
            id_em_edicao.set(id_aluno)
            ent_mat.delete(0, tk.END); ent_mat.insert(0, a[1])
            ent_nome.delete(0, tk.END); ent_nome.insert(0, a[2])
            ent_sobrenome.delete(0, tk.END); ent_sobrenome.insert(0, a[3])
            ent_usuario.delete(0, tk.END); ent_usuario.insert(0, a[4])
            ent_senha.delete(0, tk.END); ent_senha.insert(0, a[5])

        def excluir():
            sel = tv.focus()
            if not sel:
                return
            if messagebox.askyesno("Confirmar", "Deseja excluir este aluno?"):
                self.db.excluir_aluno(int(tv.item(sel, "values")[0]))
                recarregar()

        fb = tk.Frame(f, bg="white")
        fb.grid(row=0, column=6, rowspan=2, padx=15)
        tk.Button(fb, text="Gravar", command=salvar, bg="#10B981", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        tk.Button(fb, text="Editar", command=editar, bg="#3B82F6", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        tk.Button(fb, text="Apagar", command=excluir, bg="#EF4444", fg="white", relief="flat", width=8).pack(side="left", padx=2)
        recarregar()

    def tela_matriculas(self):
        self.limpar_content()
        tk.Label(self.content, text="Matrículas (Vincular Aluno à Turma)", font=("Arial", 16, "bold"), bg="#F3F4F6").pack(pady=10)

        f = tk.Frame(self.content, bg="white", padx=20, pady=20)
        f.pack(fill="x", padx=20)

        tk.Label(f, text="Aluno:", bg="white").grid(row=0, column=0)
        cb_aluno = ttk.Combobox(f, width=32, state="readonly")
        cb_aluno.grid(row=0, column=1, padx=5)

        tk.Label(f, text="Turma:", bg="white").grid(row=0, column=2)
        cb_turma = ttk.Combobox(f, width=38, state="readonly")
        cb_turma.grid(row=0, column=3, padx=5)

        mapa_aluno, mapa_turma = {}, {}

        tv = ttk.Treeview(
            self.content,
            columns=("ID_A", "ID_T", "Matrícula", "Aluno", "Disciplina", "Professor"),
            show="headings"
        )
        tv["displaycolumns"] = ("Matrícula", "Aluno", "Disciplina", "Professor")
        for col in tv["displaycolumns"]:
            tv.heading(col, text=col)
        tv.pack(fill="both", expand=True, padx=20, pady=10)

        def carregar_combos():
            mapa_aluno.clear()
            mapa_aluno.update(rotulos_unicos((a[0], f"{a[2]} {a[3]} ({a[1]})") for a in self.db.listar_alunos()))
            cb_aluno['values'] = list(mapa_aluno.keys())

            mapa_turma.clear()
            mapa_turma.update(rotulos_unicos(
                (t[0], f"{t[1]} ({t[3]} cr.) — Prof. {t[2]}") for t in self.db.listar_turmas_resumo()))
            cb_turma['values'] = list(mapa_turma.keys())

        def recarregar():
            for i in tv.get_children():
                tv.delete(i)
            for row in self.db.listar_matriculas():
                tv.insert("", "end", values=row)

        def matricular():
            try:
                ok, msg = self.db.matricular_aluno(mapa_aluno[cb_aluno.get()], mapa_turma[cb_turma.get()])
                if not ok:
                    messagebox.showwarning("Aviso", msg)
                recarregar()
            except KeyError:
                messagebox.showerror("Erro", "Selecione um aluno e uma turma válidos.")

        def remover():
            sel = tv.focus()
            if not sel:
                return
            v = tv.item(sel, "values")
            self.db.remover_matricula(int(v[0]), int(v[1]))
            recarregar()

        fb = tk.Frame(f, bg="white")
        fb.grid(row=0, column=4, padx=15)
        tk.Button(fb, text="Matricular", command=matricular, bg="#10B981", fg="white", relief="flat").pack(side="left", padx=5)
        tk.Button(fb, text="Remover Matrícula", command=remover, bg="#EF4444", fg="white", relief="flat").pack(side="left", padx=5)

        carregar_combos()
        recarregar()

    # ==========================================
    # MOTOR DE ALOCAÇÃO E AJUSTE MANUAL (SEM IDs)
    # ==========================================
    def tela_gerar_rascunho(self):
        self.limpar_content()
        tk.Label(self.content, text="Motor de Alocação Inteligente e Ajuste Manual", font=("Arial", 16, "bold"), bg="#F3F4F6").pack(pady=10)

        lbl_qualidade = tk.Label(self.content, text="Qualidade: --%", font=("Arial", 12, "bold"), fg="#10B981", bg="#F3F4F6")
        lbl_qualidade.pack(pady=5)

        btn_frame = tk.Frame(self.content, bg="#F3F4F6")
        btn_frame.pack(pady=10)

        tv = ttk.Treeview(
            self.content,
            columns=("Índice", "Disciplina", "Sala", "Professor", "Dia e Horário", "Preferência"),
            show="headings"
        )
        tv["displaycolumns"] = ("Disciplina", "Sala", "Professor", "Dia e Horário", "Preferência")
        for col in tv["displaycolumns"]:
            tv.heading(col, text=col)
        tv.pack(fill="both", expand=True, padx=20, pady=10)

        def recarregar_tabela_rascunho():
            for i in tv.get_children():
                tv.delete(i)
            turmas_map, salas_map, profs_map, horarios_map, prefs = self.db.obter_mapas_rascunho()
            profs_com_pref = {p_id for p_id, _ in prefs}
            atendidos = 0
            for idx, aloc in enumerate(self.motor.grade_rascunho):
                sem_pref = aloc["id_prof"] not in profs_com_pref
                eh_pref = (aloc["id_prof"], aloc["id_horario"]) in prefs
                if sem_pref or eh_pref:
                    atendidos += 1

                if eh_pref:
                    status_pref = "⭐ Horário Preferido"
                elif sem_pref:
                    status_pref = "✓ Sem Preferência Definida"
                else:
                    status_pref = "Fora da Preferência"

                tv.insert("", "end", values=(
                    idx,
                    turmas_map.get(aloc["id_turma"], "Turma"),
                    salas_map.get(aloc["id_sala"], "Sala"),
                    profs_map.get(aloc["id_prof"], "Professor"),
                    horarios_map.get(aloc["id_horario"], "Horário"),
                    status_pref
                ))
            if self.motor.grade_rascunho:
                score = round((atendidos / len(self.motor.grade_rascunho)) * 100, 2)
                self.motor.score_qualidade = score
                lbl_qualidade.config(text=f"Qualidade: {score}% das preferências atendidas")
            else:
                lbl_qualidade.config(text="Qualidade: --%")

        def processar_algoritmo():
            sucesso, msg = self.motor.gerar_grade_rascunho()
            recarregar_tabela_rascunho()
            if sucesso:
                messagebox.showinfo("Sucesso", msg)
            else:
                messagebox.showwarning("Aviso", msg)

        def ajustar_manualmente():
            sel = tv.focus()
            if not sel:
                messagebox.showwarning("Aviso", "Selecione uma aula na tabela para ajustar.")
                return
            valores = tv.item(sel, "values")
            idx_memoria = int(valores[0])
            aloc_atual = self.motor.grade_rascunho[idx_memoria]

            _, salas_map, _, horarios_map, _ = self.db.obter_mapas_rascunho()
            inv_salas = rotulos_unicos(salas_map.items())
            inv_horarios = rotulos_unicos(horarios_map.items())
            rotulo_sala = {s_id: rotulo for rotulo, s_id in inv_salas.items()}
            rotulo_horario = {h_id: rotulo for rotulo, h_id in inv_horarios.items()}

            modal = tk.Toplevel(self.root)
            modal.title("Ajuste Manual da Grade")
            modal.geometry("380x260")
            modal.configure(bg="white")
            modal.transient(self.root)
            modal.wait_visibility()
            modal.grab_set()

            tk.Label(modal, text=f"Disciplina: {valores[1]}", bg="white", font=("Arial", 11, "bold")).pack(pady=(15, 5))
            tk.Label(modal, text=f"Professor: {valores[3]}", bg="white", fg="#4B5563").pack(pady=(0, 12))

            tk.Label(modal, text="Novo Dia e Horário:", bg="white").pack()
            cb_h = ttk.Combobox(modal, values=list(inv_horarios.keys()), width=38, state="readonly")
            cb_h.set(rotulo_horario.get(aloc_atual["id_horario"], ""))
            cb_h.pack(pady=5)

            tk.Label(modal, text="Nova Sala:", bg="white").pack()
            cb_s = ttk.Combobox(modal, values=list(inv_salas.keys()), width=38, state="readonly")
            cb_s.set(rotulo_sala.get(aloc_atual["id_sala"], ""))
            cb_s.pack(pady=5)

            def confirmar_ajuste():
                nh = inv_horarios.get(cb_h.get())
                ns = inv_salas.get(cb_s.get())
                if not nh or not ns:
                    return
                if (nh, ns) != (aloc_atual['id_horario'], aloc_atual['id_sala']):
                    erro = self.motor.validar_ajuste(idx_memoria, nh, ns)
                    if erro:
                        messagebox.showerror("Ajuste inválido", erro, parent=modal)
                        return
                self.motor.grade_rascunho[idx_memoria]["id_horario"] = nh
                self.motor.grade_rascunho[idx_memoria]["id_sala"] = ns
                recarregar_tabela_rascunho()
                modal.destroy()

            tk.Button(modal, text="Confirmar Alteração", command=confirmar_ajuste,
                      bg="#F59E0B", fg="white", relief="flat", pady=6, padx=15).pack(pady=15)

        def confirmar_e_salvar():
            sucesso, msg = self.motor.salvar_grade_definitiva()
            if sucesso:
                messagebox.showinfo("Gravação Concluída", msg)
                self.tela_consultar_oficial()
            else:
                messagebox.showerror("Erro", msg)

        tk.Button(btn_frame, text="1. Gerar Rascunho", command=processar_algoritmo, bg="#3B82F6", fg="white", relief="flat").pack(side="left", padx=5)
        tk.Button(btn_frame, text="2. Ajustar Selecionada", command=ajustar_manualmente, bg="#F59E0B", fg="white", relief="flat").pack(side="left", padx=5)
        tk.Button(btn_frame, text="3. Validar e Gravar", command=confirmar_e_salvar, bg="#10B981", fg="white", relief="flat").pack(side="left", padx=5)
        recarregar_tabela_rascunho()

    # ==========================================
    # TELAS DO PROFESSOR E CONSULTA OFICIAL
    # ==========================================
    def tela_disponibilidade_prof(self, prof_id):
        self.limpar_content()
        tk.Label(self.content, text="Disponibilidade e Preferências de Horário", font=("Arial", 16, "bold"),
                 fg="#1F2937", bg="#F3F4F6").pack(pady=(15, 2))
        tk.Label(self.content, text="Defina preferências por turno ou clique nos horários da grade abaixo para bloquear/liberar individualmente.",
                 font=("Arial", 9), fg="#6B7280", bg="#F3F4F6").pack(pady=(0, 10))

        if prof_id is None:
            tk.Label(self.content, text="Perfil de professor não vinculado a este usuário.",
                     font=("Arial", 11), fg="#EF4444", bg="#F3F4F6").pack(pady=20)
            return

        horarios, bloqueados_db, preferidos_db = self.db.obter_disponibilidade_completa_prof(prof_id)
        bloqueados_set = set(bloqueados_db)
        preferidos_set = set(preferidos_db) - bloqueados_set

        def turno_de(hora_ini):
            if hora_ini < "12:00":
                return "Manhã"
            if hora_ini < "18:00":
                return "Tarde"
            return "Noite"

        ids_por_turno = {"Manhã": [], "Tarde": [], "Noite": []}
        mapa_horario_id = {}
        for h_id, dia, h_ini, h_fim in horarios:
            ids_por_turno[turno_de(h_ini)].append(h_id)
            mapa_horario_id[(dia, h_ini)] = h_id

        # 1. CARTÕES SUPERIORES POR TURNO
        cards_frame = tk.Frame(self.content, bg="#F3F4F6")
        cards_frame.pack(fill="x", padx=20, pady=(0, 8))
        for col in range(3):
            cards_frame.columnconfigure(col, weight=1)

        turnos_info = [
            ("Manhã", "07:30 às 11:50"),
            ("Tarde", "13:30 às 18:00"),
            ("Noite", "18:30 às 22:00"),
        ]

        controles = {}
        celulas_ui = {}

        def atualizar_grade_visual():
            for h_id, (box, lbl) in celulas_ui.items():
                if h_id in bloqueados_set:
                    bg, fg, txt = "#FEE2E2", "#991B1B", "🚫 Indisponível"
                elif h_id in preferidos_set:
                    bg, fg, txt = "#FEF3C7", "#92400E", "⭐ Preferido"
                else:
                    bg, fg, txt = "#ECFDF5", "#065F46", "✓ Disponível"
                box.config(bg=bg)
                lbl.config(bg=bg, fg=fg, text=txt)

        for idx, (turno, faixa) in enumerate(turnos_info):
            ids_t = ids_por_turno[turno]
            tudo_bloq = bool(ids_t) and all(i in bloqueados_set for i in ids_t)
            algum_pref = bool(ids_t) and any(i in preferidos_set for i in ids_t) and not tudo_bloq

            card = tk.Frame(cards_frame, bg="white", padx=14, pady=10,
                            highlightbackground="#D1D5DB", highlightthickness=1)
            card.grid(row=0, column=idx, padx=5, sticky="nsew")

            tk.Label(card, text=f"{turno} ({faixa})", font=("Arial", 10, "bold"),
                     fg="#111827", bg="white").pack(anchor="w")

            row_chk = tk.Frame(card, bg="white")
            row_chk.pack(anchor="w", pady=(6, 0))

            var_pref = tk.BooleanVar(value=algum_pref)
            var_bloq = tk.BooleanVar(value=tudo_bloq)

            def on_pref(t=turno, vp=var_pref, vb=var_bloq):
                ids_turno = set(ids_por_turno[t])
                if vp.get():
                    vb.set(False)
                    if ids_turno.issubset(bloqueados_set):
                        bloqueados_set.difference_update(ids_turno)
                    for h_id in ids_turno:
                        if h_id not in bloqueados_set:
                            preferidos_set.add(h_id)
                else:
                    preferidos_set.difference_update(ids_turno)
                atualizar_grade_visual()

            def on_bloq(t=turno, vp=var_pref, vb=var_bloq):
                ids_turno = set(ids_por_turno[t])
                if vb.get():
                    vp.set(False)
                    preferidos_set.difference_update(ids_turno)
                    bloqueados_set.update(ids_turno)
                else:
                    bloqueados_set.difference_update(ids_turno)
                atualizar_grade_visual()

            tk.Checkbutton(
                row_chk, text="⭐ Preferência", variable=var_pref, command=on_pref,
                font=("Arial", 9, "bold"), fg="#92400E", bg="white", activebackground="white", cursor="hand2"
            ).pack(side="left", padx=(0, 10))

            tk.Checkbutton(
                row_chk, text="🚫 Bloquear Turno", variable=var_bloq, command=on_bloq,
                font=("Arial", 9, "bold"), fg="#991B1B", bg="white", activebackground="white", cursor="hand2"
            ).pack(side="left")

            controles[turno] = (var_pref, var_bloq)

        # 2. GRADE INTERATIVA POR HORÁRIO INDIVIDUAL
        wrapper = tk.Frame(self.content, bg="#F3F4F6")
        wrapper.pack(fill="both", expand=True, padx=20, pady=(0, 8))

        canvas = tk.Canvas(wrapper, bg="#FFFFFF", highlightthickness=1, highlightbackground="#D1D5DB")
        scrollbar = ttk.Scrollbar(wrapper, orient="vertical", command=canvas.yview)
        grid_frame = tk.Frame(canvas, bg="#FFFFFF", padx=15, pady=12)

        grid_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=grid_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def _on_mousewheel(event):
            if canvas.winfo_exists():
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        dias_db = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira"]
        dias_label = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta"]

        tk.Label(grid_frame, text="Horário", font=("Arial", 9, "bold"), bg="#FFFFFF", fg="#374151", width=9).grid(row=0, column=0, pady=(0, 4))
        for col_idx, nome_dia in enumerate(dias_label, start=1):
            tk.Label(
                grid_frame, text=nome_dia, font=("Arial", 10, "bold"),
                bg="#BFDBFE", fg="#1E3A8A", width=18, pady=4
            ).grid(row=0, column=col_idx, padx=2, pady=(0, 4), sticky="nsew")

        horarios_unicos = sorted({(h[2], h[3]) for h in horarios}, key=lambda x: x[0])

        def alternar_celula(h_id, turno):
            ids_t = set(ids_por_turno[turno])
            vp, vb = controles[turno]

            if h_id in bloqueados_set:
                # Indisponível -> Disponível (Neutro)
                bloqueados_set.remove(h_id)
            elif h_id in preferidos_set:
                # Preferido -> Indisponível
                preferidos_set.remove(h_id)
                bloqueados_set.add(h_id)
            else:
                # Disponível (Neutro) -> Preferido
                preferidos_set.add(h_id)

            # Mantém os checkboxes superiores do turno sincronizados
            tudo_bloq = bool(ids_t) and ids_t.issubset(bloqueados_set)
            vb.set(tudo_bloq)
            vp.set(
                bool(ids_t)
                and not tudo_bloq
                and any(i in preferidos_set for i in ids_t)
                and all((i in preferidos_set or i in bloqueados_set) for i in ids_t)
            )

            atualizar_grade_visual()

        row_atual = 1
        for idx, (h_ini, h_fim) in enumerate(horarios_unicos):
            turno_atual = turno_de(h_ini)
            prox_turno = turno_de(horarios_unicos[idx + 1][0]) if idx + 1 < len(horarios_unicos) else None
            ultimo_do_turno = (prox_turno != turno_atual)

            texto_hora = f"{h_ini}\n{h_fim}" if ultimo_do_turno else h_ini
            tk.Label(
                grid_frame, text=texto_hora, font=("Consolas", 9, "bold"),
                bg="#FFFFFF", fg="#374151", justify="right", anchor="e", width=8
            ).grid(row=row_atual, column=0, padx=(0, 6), pady=1, sticky="ns")

            for col_idx, dia_db in enumerate(dias_db, start=1):
                h_id = mapa_horario_id.get((dia_db, h_ini))
                box = tk.Frame(
                    grid_frame, bg="#ECFDF5", highlightbackground="#9CA3AF",
                    highlightthickness=1, width=145, height=30, cursor="hand2"
                )
                box.grid_propagate(False)
                box.grid(row=row_atual, column=col_idx, padx=2, pady=1)

                lbl = tk.Label(box, text="", font=("Arial", 8, "bold"), bg="#ECFDF5", cursor="hand2")
                lbl.place(relx=0.5, rely=0.5, anchor="center")

                if h_id is not None:
                    celulas_ui[h_id] = (box, lbl)
                    box.bind("<Button-1>", lambda e, hid=h_id, t=turno_atual: alternar_celula(hid, t))
                    lbl.bind("<Button-1>", lambda e, hid=h_id, t=turno_atual: alternar_celula(hid, t))

            row_atual += 1
            if ultimo_do_turno and prox_turno is not None:
                tk.Frame(grid_frame, bg="#FFFFFF", height=10).grid(row=row_atual, column=0, columnspan=6)
                row_atual += 1

        atualizar_grade_visual()

        # 3. BOTÃO SALVAR
        def salvar_tudo():
            if len(bloqueados_set) >= len(horarios) and len(horarios) > 0:
                messagebox.showwarning("Aviso", "Você bloqueou todos os horários da semana. Libere ao menos um horário.")
                return
            ok, msg = self.db.salvar_disponibilidade_completa_prof(prof_id, preferidos_set, bloqueados_set)
            if ok:
                messagebox.showinfo("Salvo", msg)
            else:
                messagebox.showwarning("Aviso", msg)

        tk.Button(
            self.content, text="Salvar Disponibilidade e Preferências", command=salvar_tudo,
            bg="#10B981", fg="white", font=("Arial", 10, "bold"), relief="flat", padx=25, pady=8, cursor="hand2"
        ).pack(pady=(4, 12))

    def tela_consultar_oficial(self, filtro_prof=None, filtro_aluno=None):
        self.limpar_content()
        titulo = "Grade Horária Oficial"
        if filtro_prof:
            titulo = "Minhas Aulas Alocadas"
        elif filtro_aluno:
            titulo = "Minhas Disciplinas Matriculadas"

        tk.Label(self.content, text=titulo, font=("Arial", 16, "bold"), bg="#F3F4F6").pack(pady=20)

        tv = ttk.Treeview(self.content, columns=("Dia", "Período", "Disciplina", "Sala", "Professor"), show="headings")
        for col in tv["columns"]:
            tv.heading(col, text=col)
        tv.pack(fill="both", expand=True, padx=20, pady=20)

        for row in self.db.consultar_grade_oficial(filtro_prof=filtro_prof, filtro_aluno=filtro_aluno):
            tv.insert("", "end", values=row)

    def tela_grade_aluno(self, aluno_id):
        self.limpar_content()
        tk.Label(self.content, text="Minha Grade Horária Semanal", font=("Arial", 16, "bold"),
                 fg="#1F2937", bg="#F3F4F6").pack(pady=(15, 5))
        tk.Label(self.content, text="Disciplinas matriculadas organizadas por dia e turno",
                 font=("Arial", 9), fg="#6B7280", bg="#F3F4F6").pack(pady=(0, 10))

        # Container com barra de rolagem para comportar Manhã, Tarde e Noite
        wrapper = tk.Frame(self.content, bg="#F3F4F6")
        wrapper.pack(fill="both", expand=True, padx=20, pady=(0, 15))

        canvas = tk.Canvas(wrapper, bg="#FFFFFF", highlightthickness=1, highlightbackground="#D1D5DB")
        scrollbar = ttk.Scrollbar(wrapper, orient="vertical", command=canvas.yview)
        grid_frame = tk.Frame(canvas, bg="#FFFFFF", padx=15, pady=15)

        grid_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=grid_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def _on_mousewheel(event):
            if canvas.winfo_exists():
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        dias_db = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira"]
        dias_label = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta"]

        # Cabeçalho azul igual ao modelo
        tk.Label(grid_frame, text="", width=9, bg="#FFFFFF").grid(row=0, column=0, padx=2, pady=2)
        for col_idx, nome_dia in enumerate(dias_label, start=1):
            tk.Label(
                grid_frame,
                text=nome_dia,
                font=("Arial", 10, "bold"),
                bg="#BFDBFE",
                fg="#1E3A8A",
                width=18,
                pady=5
            ).grid(row=0, column=col_idx, padx=2, pady=(0, 4), sticky="nsew")

        # Obtém os períodos únicos ordenados do banco
        horarios_unicos = sorted({(h[2], h[3]) for h in self.db.listar_horarios()}, key=lambda x: x[0])

        # Mapeia aulas matriculadas do aluno por (dia_semana, hora_inicio)
        aulas = self.db.consultar_grade_matriz_aluno(aluno_id)
        mapa_aulas = {}
        for dia, h_ini, h_fim, disc_nome, sala_num, prof_nome in aulas:
            mapa_aulas[(dia, h_ini)] = (disc_nome, sala_num, prof_nome)

        def turno_de(hora_ini):
            if hora_ini < "12:00":
                return "Manhã"
            if hora_ini < "18:00":
                return "Tarde"
            return "Noite"

        row_atual = 1
        for idx, (h_ini, h_fim) in enumerate(horarios_unicos):
            turno_atual = turno_de(h_ini)
            prox_turno = turno_de(horarios_unicos[idx + 1][0]) if idx + 1 < len(horarios_unicos) else None
            ultimo_do_turno = (prox_turno != turno_atual)

            # Rótulo de horário na esquerda (exibe início e fim no fechamento do turno)
            texto_hora = f"{h_ini}\n{h_fim}" if ultimo_do_turno else h_ini
            tk.Label(
                grid_frame,
                text=texto_hora,
                font=("Consolas", 9, "bold"),
                bg="#FFFFFF",
                fg="#374151",
                justify="right",
                anchor="e",
                width=8
            ).grid(row=row_atual, column=0, padx=(0, 6), pady=1, sticky="ns")

            # Células dos dias da semana
            for col_idx, dia_db in enumerate(dias_db, start=1):
                dados = mapa_aulas.get((dia_db, h_ini))
                if dados:
                    disc_nome, sala_num, prof_nome = dados
                    texto_celula = f"{disc_nome}\nSala {sala_num}"
                    bg_celula = "#EFF6FF"
                else:
                    texto_celula = ""
                    bg_celula = "#FFFFFF"

                celula = tk.Frame(
                    grid_frame,
                    bg=bg_celula,
                    highlightbackground="#4B5563",
                    highlightthickness=1,
                    width=145,
                    height=38
                )
                celula.grid_propagate(False)
                celula.grid(row=row_atual, column=col_idx, padx=2, pady=1)

                tk.Label(
                    celula,
                    text=texto_celula,
                    font=("Arial", 8, "bold"),
                    bg=bg_celula,
                    fg="#111827",
                    justify="center",
                    wraplength=135
                ).place(relx=0.5, rely=0.5, anchor="center")

            row_atual += 1

            # Espaçamento visual entre Manhã, Tarde e Noite
            if ultimo_do_turno and prox_turno is not None:
                tk.Frame(grid_frame, bg="#FFFFFF", height=12).grid(row=row_atual, column=0, columnspan=6)
                row_atual += 1


if __name__ == "__main__":
    root = tk.Tk()
    app = AppController(root)
    root.mainloop()