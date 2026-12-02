import sqlite3

from motor import carregar_contexto, problemas_alocacao
from tempo import minutos, formatar

class BancoDeDados:
    def __init__(self, db_name="alocacao_final.db"):
        self.db_name = db_name
        self.criar_tabelas()
        self.migrar_tabelas()
        self.inserir_dados_iniciais()

    def conectar(self):
        return sqlite3.connect(self.db_name)

    def criar_tabelas(self):
        with self.conectar() as conn:
            c = conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                login TEXT UNIQUE NOT NULL,
                senha TEXT NOT NULL,
                perfil TEXT NOT NULL
            )''')
            c.execute('''CREATE TABLE IF NOT EXISTS recursos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL
            )''')
            c.execute('''CREATE TABLE IF NOT EXISTS salas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                numero TEXT NOT NULL,
                capacidade INTEGER NOT NULL
            )''')
            c.execute('''CREATE TABLE IF NOT EXISTS disciplinas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                creditos INTEGER NOT NULL DEFAULT 4
            )''')
            c.execute('''CREATE TABLE IF NOT EXISTS professores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_usuario INTEGER UNIQUE,
                nome TEXT NOT NULL,
                sobrenome TEXT NOT NULL
            )''')
            c.execute('''CREATE TABLE IF NOT EXISTS alunos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_usuario INTEGER UNIQUE,
                matricula TEXT UNIQUE NOT NULL,
                nome TEXT NOT NULL,
                sobrenome TEXT NOT NULL
            )''')
            c.execute('''CREATE TABLE IF NOT EXISTS matriculas (
                id_aluno INTEGER,
                id_turma INTEGER,
                PRIMARY KEY (id_aluno, id_turma)
            )''')
            c.execute('''CREATE TABLE IF NOT EXISTS sala_recursos (
                id_sala INTEGER,
                id_recurso INTEGER,
                PRIMARY KEY (id_sala, id_recurso)
            )''')
            c.execute('''CREATE TABLE IF NOT EXISTS disciplina_recursos (
                id_disciplina INTEGER,
                id_recurso INTEGER,
                PRIMARY KEY (id_disciplina, id_recurso)
            )''')
            c.execute('''CREATE TABLE IF NOT EXISTS turmas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_disciplina INTEGER,
                alunos INTEGER,
                id_prof INTEGER
            )''')
            c.execute('''CREATE TABLE IF NOT EXISTS horarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dia_semana TEXT,
                hora_inicio TEXT,
                hora_fim TEXT
            )''')
            c.execute('''CREATE TABLE IF NOT EXISTS prof_indisponibilidade (
                id_prof INTEGER,
                id_horario INTEGER,
                PRIMARY KEY (id_prof, id_horario)
            )''')
            c.execute('''CREATE TABLE IF NOT EXISTS prof_preferencias (
                id_prof INTEGER,
                id_horario INTEGER,
                PRIMARY KEY (id_prof, id_horario)
            )''')
            c.execute('''CREATE TABLE IF NOT EXISTS grade (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_turma INTEGER,
                id_sala INTEGER,
                id_prof INTEGER,
                id_horario INTEGER
            )''')
            conn.commit()

    def migrar_tabelas(self):
        """Adiciona colunas novas em bancos já existentes sem apagar os dados."""
        with self.conectar() as conn:
            c = conn.cursor()

            cols_disc = [row[1] for row in c.execute("PRAGMA table_info(disciplinas)")]
            if "creditos" not in cols_disc:
                c.execute("ALTER TABLE disciplinas ADD COLUMN creditos INTEGER NOT NULL DEFAULT 4")

            cols_prof = [row[1] for row in c.execute("PRAGMA table_info(professores)")]
            if "id_usuario" not in cols_prof:
                c.execute("ALTER TABLE professores ADD COLUMN id_usuario INTEGER")
            if "sobrenome" not in cols_prof:
                c.execute("ALTER TABLE professores ADD COLUMN sobrenome TEXT NOT NULL DEFAULT ''")

            cols_aluno = [row[1] for row in c.execute("PRAGMA table_info(alunos)")]
            if "id_usuario" not in cols_aluno:
                c.execute("ALTER TABLE alunos ADD COLUMN id_usuario INTEGER")
            if "sobrenome" not in cols_aluno:
                c.execute("ALTER TABLE alunos ADD COLUMN sobrenome TEXT NOT NULL DEFAULT ''")

            conn.commit()

    def inserir_dados_iniciais(self):
        with self.conectar() as conn:
            c = conn.cursor()
            c.execute("SELECT COUNT(*) FROM usuarios")
            if c.fetchone()[0] == 0:
                c.execute("INSERT INTO usuarios (login, senha, perfil) VALUES (?, ?, ?)", ('coord', '123', 'Coordenador'))

                c.execute("INSERT INTO usuarios (login, senha, perfil) VALUES (?, ?, ?)", ('prof', '123', 'Professor'))
                id_user_prof = c.lastrowid
                c.execute("INSERT INTO professores (id_usuario, nome, sobrenome) VALUES (?, ?, ?)", (id_user_prof, 'Carlos', 'Silva'))

                c.execute("INSERT INTO usuarios (login, senha, perfil) VALUES (?, ?, ?)", ('aluno', '123', 'Aluno'))
                id_user_aluno = c.lastrowid
                c.execute("INSERT INTO alunos (id_usuario, matricula, nome, sobrenome) VALUES (?, ?, ?, ?)",
                          (id_user_aluno, '20260001', 'Ana', 'Souza'))

                periodos = [
                    ('07:30', '08:20'), ('08:20', '09:10'), ('09:10', '10:00'),
                    ('10:10', '11:00'), ('11:00', '11:50'),
                    ('13:30', '14:20'), ('14:20', '15:10'), ('15:10', '16:00'),
                    ('16:20', '17:10'), ('17:10', '18:00'),
                    ('18:30', '19:20'), ('19:20', '20:10'),
                    ('20:20', '21:10'), ('21:10', '22:00')
                ]
                dias = ['Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira']
                horarios_db = [(dia, ini, fim) for dia in dias for ini, fim in periodos]
                c.executemany("INSERT INTO horarios (dia_semana, hora_inicio, hora_fim) VALUES (?, ?, ?)", horarios_db)
            conn.commit()

    # --- AUTENTICAÇÃO E REGISTRO DE ALUNO ---
    def autenticar_usuario(self, login, senha):
        with self.conectar() as conn:
            return conn.execute("SELECT id, perfil FROM usuarios WHERE login=? AND senha=?", (login, senha)).fetchone()

    def registrar_aluno(self, nome, sobrenome, login, senha):
        try:
            with self.conectar() as conn:
                c = conn.cursor()
                c.execute("INSERT INTO usuarios (login, senha, perfil) VALUES (?, ?, 'Aluno')", (login, senha))
                id_usuario = c.lastrowid
                matricula = f"2026{id_usuario:04d}"
                c.execute("INSERT INTO alunos (id_usuario, matricula, nome, sobrenome) VALUES (?, ?, ?, ?)",
                          (id_usuario, matricula, nome, sobrenome))
                conn.commit()
            return True, f"Cadastro realizado! Sua matrícula é {matricula}."
        except sqlite3.IntegrityError:
            return False, "Este nome de usuário já está em uso."

    def obter_prof_id_por_usuario(self, id_usuario):
        with self.conectar() as conn:
            row = conn.execute("SELECT id FROM professores WHERE id_usuario=?", (id_usuario,)).fetchone()
            return row[0] if row else None

    def obter_aluno_id_por_usuario(self, id_usuario):
        with self.conectar() as conn:
            row = conn.execute("SELECT id FROM alunos WHERE id_usuario=?", (id_usuario,)).fetchone()
            return row[0] if row else None

    def obter_nome_usuario(self, id_usuario):
        with self.conectar() as conn:
            row = conn.execute("SELECT nome, sobrenome FROM alunos WHERE id_usuario=?", (id_usuario,)).fetchone()
            if row:
                return f"{row[0]} {row[1]}".strip()
            row = conn.execute("SELECT nome, sobrenome FROM professores WHERE id_usuario=?", (id_usuario,)).fetchone()
            if row:
                return f"{row[0]} {row[1]}".strip()
            row = conn.execute("SELECT login FROM usuarios WHERE id=?", (id_usuario,)).fetchone()
            return row[0] if row else "Usuário"

    # --- HORÁRIOS ---
    def listar_horarios(self):
        with self.conectar() as conn:
            return conn.execute("SELECT id, dia_semana, hora_inicio, hora_fim FROM horarios").fetchall()

    def salvar_horario(self, dia, inicio, fim, id_horario=0):
        ini, termino = minutos(inicio), minutos(fim)
        if ini is None or termino is None:
            return False, "Informe os horários no formato HH:MM (ex.: 07:30)."
        if termino <= ini:
            return False, "O fim deve ser posterior ao início."
        inicio, fim = formatar(ini), formatar(termino)
        with self.conectar() as conn:
            for o_ini, o_fim in conn.execute(
                    "SELECT hora_inicio, hora_fim FROM horarios WHERE dia_semana=? AND id<>?", (dia, id_horario)):
                a, b = minutos(o_ini), minutos(o_fim)
                if a is not None and b is not None and ini < b and a < termino:
                    return False, f"Sobrepõe o horário {o_ini} às {o_fim} de {dia}."
            if id_horario == 0:
                conn.execute("INSERT INTO horarios (dia_semana, hora_inicio, hora_fim) VALUES (?, ?, ?)", (dia, inicio, fim))
            else:
                conn.execute("UPDATE horarios SET dia_semana=?, hora_inicio=?, hora_fim=? WHERE id=?", (dia, inicio, fim, id_horario))
        return True, "Horário salvo."

    def excluir_horario(self, id_horario):
        with self.conectar() as conn:
            if conn.execute("SELECT 1 FROM grade WHERE id_horario=?", (id_horario,)).fetchone():
                return False, "Horário em uso na grade oficial."
            conn.execute("DELETE FROM prof_indisponibilidade WHERE id_horario=?", (id_horario,))
            conn.execute("DELETE FROM prof_preferencias WHERE id_horario=?", (id_horario,))
            conn.execute("DELETE FROM horarios WHERE id=?", (id_horario,))
            return True, "Horário excluído."

    # --- RECURSOS ---
    def listar_recursos(self):
        with self.conectar() as conn:
            return conn.execute("SELECT id, nome FROM recursos").fetchall()

    def listar_recursos_detalhado(self):
        with self.conectar() as conn:
            recursos = conn.execute("SELECT id, nome FROM recursos").fetchall()
            resultado = []
            for r_id, r_nome in recursos:
                salas = [s[0] for s in conn.execute("""
                    SELECT s.numero FROM salas s
                    JOIN sala_recursos sr ON s.id = sr.id_sala
                    WHERE sr.id_recurso = ?
                """, (r_id,))]
                discs = [d[0] for d in conn.execute("""
                    SELECT d.nome FROM disciplinas d
                    JOIN disciplina_recursos dr ON d.id = dr.id_disciplina
                    WHERE dr.id_recurso = ?
                """, (r_id,))]
                resultado.append((
                    r_id,
                    r_nome,
                    ", ".join(salas) if salas else "Nenhuma sala",
                    ", ".join(discs) if discs else "Nenhuma disciplina"
                ))
            return resultado

    def salvar_recurso(self, nome, id_recurso=0):
        with self.conectar() as conn:
            if id_recurso == 0:
                conn.execute("INSERT INTO recursos (nome) VALUES (?)", (nome,))
            else:
                conn.execute("UPDATE recursos SET nome=? WHERE id=?", (nome, id_recurso))

    def excluir_recurso(self, id_recurso):
        with self.conectar() as conn:
            conn.execute("DELETE FROM sala_recursos WHERE id_recurso=?", (id_recurso,))
            conn.execute("DELETE FROM disciplina_recursos WHERE id_recurso=?", (id_recurso,))
            conn.execute("DELETE FROM recursos WHERE id=?", (id_recurso,))

    # --- DISCIPLINAS (COM CRÉDITOS) ---
    def listar_disciplinas(self):
        with self.conectar() as conn:
            return conn.execute("SELECT id, nome, creditos FROM disciplinas").fetchall()

    def listar_disciplinas_detalhado(self):
        with self.conectar() as conn:
            discs = conn.execute("SELECT id, nome, creditos FROM disciplinas").fetchall()
            salas = conn.execute("SELECT id, numero FROM salas").fetchall()
            rec_por_sala = {
                s_id: {r[0] for r in conn.execute("SELECT id_recurso FROM sala_recursos WHERE id_sala=?", (s_id,))}
                for s_id, _ in salas
            }
            resultado = []
            for d_id, d_nome, d_cred in discs:
                reqs = conn.execute("""
                    SELECT r.id, r.nome FROM recursos r
                    JOIN disciplina_recursos dr ON r.id = dr.id_recurso
                    WHERE dr.id_disciplina = ?
                """, (d_id,)).fetchall()
                req_ids = {r[0] for r in reqs}
                req_nomes = [r[1] for r in reqs]

                salas_comp = [s_num for s_id, s_num in salas if req_ids.issubset(rec_por_sala[s_id])]
                resultado.append((
                    d_id,
                    d_nome,
                    f"{d_cred} créditos",
                    ", ".join(req_nomes) if req_nomes else "Nenhum (Sala Comum)",
                    ", ".join(salas_comp) if salas_comp else "Nenhuma sala compatível"
                ))
            return resultado

    def listar_recursos_disciplina(self, id_disc):
        with self.conectar() as conn:
            return {r[0] for r in conn.execute("SELECT id_recurso FROM disciplina_recursos WHERE id_disciplina=?", (id_disc,))}

    def salvar_disciplina(self, nome, creditos, ids_recursos, id_disc=0):
        if creditos < 1:
            return False, "Os créditos devem ser maiores que zero."
        with self.conectar() as conn:
            c = conn.cursor()
            if id_disc == 0:
                c.execute("INSERT INTO disciplinas (nome, creditos) VALUES (?, ?)", (nome, creditos))
                id_disc = c.lastrowid
            else:
                c.execute("UPDATE disciplinas SET nome=?, creditos=? WHERE id=?", (nome, creditos, id_disc))
                c.execute("DELETE FROM disciplina_recursos WHERE id_disciplina=?", (id_disc,))
            for id_rec in ids_recursos:
                c.execute("INSERT INTO disciplina_recursos (id_disciplina, id_recurso) VALUES (?, ?)", (id_disc, id_rec))
        return True, "Disciplina salva."

    def excluir_disciplina(self, id_disc):
        with self.conectar() as conn:
            if conn.execute("SELECT 1 FROM turmas WHERE id_disciplina=?", (id_disc,)).fetchone():
                return False, "Não é possível excluir: existem turmas vinculadas a esta disciplina."
            conn.execute("DELETE FROM disciplina_recursos WHERE id_disciplina=?", (id_disc,))
            conn.execute("DELETE FROM disciplinas WHERE id=?", (id_disc,))
            return True, "Disciplina excluída."

    # --- SALAS ---
    def listar_salas(self):
        with self.conectar() as conn:
            return conn.execute("SELECT id, numero, capacidade FROM salas").fetchall()

    def listar_salas_detalhado(self):
        with self.conectar() as conn:
            salas = conn.execute("SELECT id, numero, capacidade FROM salas").fetchall()
            discs = conn.execute("SELECT id, nome FROM disciplinas").fetchall()
            req_por_disc = {
                d_id: {r[0] for r in conn.execute("SELECT id_recurso FROM disciplina_recursos WHERE id_disciplina=?", (d_id,))}
                for d_id, _ in discs
            }
            resultado = []
            for s_id, s_num, s_cap in salas:
                recs = conn.execute("""
                    SELECT r.id, r.nome FROM recursos r
                    JOIN sala_recursos sr ON r.id = sr.id_recurso
                    WHERE sr.id_sala = ?
                """, (s_id,)).fetchall()
                rec_ids = {r[0] for r in recs}
                rec_nomes = [r[1] for r in recs]

                discs_comp = [d_nome for d_id, d_nome in discs if req_por_disc[d_id].issubset(rec_ids)]
                resultado.append((
                    s_id,
                    s_num,
                    f"{s_cap} alunos",
                    ", ".join(rec_nomes) if rec_nomes else "Nenhum (Sala Comum)",
                    ", ".join(discs_comp) if discs_comp else "Nenhuma disciplina cadastrada"
                ))
            return resultado

    def listar_recursos_sala(self, id_sala):
        with self.conectar() as conn:
            return {r[0] for r in conn.execute("SELECT id_recurso FROM sala_recursos WHERE id_sala=?", (id_sala,))}

    def salvar_sala(self, numero, capacidade, ids_recursos, id_sala=0):
        if capacidade < 1:
            return False, "A capacidade deve ser maior que zero."
        with self.conectar() as conn:
            c = conn.cursor()
            if id_sala == 0:
                c.execute("INSERT INTO salas (numero, capacidade) VALUES (?, ?)", (numero, capacidade))
                id_sala = c.lastrowid
            else:
                c.execute("UPDATE salas SET numero=?, capacidade=? WHERE id=?", (numero, capacidade, id_sala))
                c.execute("DELETE FROM sala_recursos WHERE id_sala=?", (id_sala,))
            for id_rec in ids_recursos:
                c.execute("INSERT INTO sala_recursos (id_sala, id_recurso) VALUES (?, ?)", (id_sala, id_rec))
        return True, "Sala salva."

    def excluir_sala(self, id_sala):
        with self.conectar() as conn:
            if conn.execute("SELECT 1 FROM grade WHERE id_sala=?", (id_sala,)).fetchone():
                return False, "Não é possível excluir uma sala em uso na grade oficial."
            conn.execute("DELETE FROM sala_recursos WHERE id_sala=?", (id_sala,))
            conn.execute("DELETE FROM salas WHERE id=?", (id_sala,))
            return True, "Sala excluída."

    # --- PROFESSORES ---
    def listar_professores(self):
        with self.conectar() as conn:
            return conn.execute("""
                SELECT p.id, p.nome, p.sobrenome, COALESCE(u.login, ''), COALESCE(u.senha, '')
                FROM professores p
                LEFT JOIN usuarios u ON p.id_usuario = u.id
            """).fetchall()

    def listar_professores_detalhado(self):
        with self.conectar() as conn:
            profs = conn.execute("""
                SELECT p.id, p.nome, p.sobrenome, COALESCE(u.login, '-')
                FROM professores p
                LEFT JOIN usuarios u ON p.id_usuario = u.id
            """).fetchall()
            resultado = []
            for p_id, nome, sobrenome, login in profs:
                discs = [f"{d[0]} ({d[1]} cr.)" for d in conn.execute("""
                    SELECT d.nome, d.creditos FROM turmas t
                    JOIN disciplinas d ON t.id_disciplina = d.id
                    WHERE t.id_prof = ?
                """, (p_id,))]
                resultado.append((
                    p_id,
                    f"{nome} {sobrenome}",
                    login,
                    ", ".join(discs) if discs else "Nenhuma turma"
                ))
            return resultado

    def salvar_professor(self, nome, sobrenome, login, senha, id_prof=0):
        try:
            with self.conectar() as conn:
                c = conn.cursor()
                if id_prof == 0:
                    c.execute("INSERT INTO usuarios (login, senha, perfil) VALUES (?, ?, 'Professor')", (login, senha))
                    id_user = c.lastrowid
                    c.execute("INSERT INTO professores (id_usuario, nome, sobrenome) VALUES (?, ?, ?)",
                              (id_user, nome, sobrenome))
                else:
                    row = c.execute("SELECT id_usuario FROM professores WHERE id=?", (id_prof,)).fetchone()
                    c.execute("UPDATE professores SET nome=?, sobrenome=? WHERE id=?", (nome, sobrenome, id_prof))
                    if row and row[0]:
                        c.execute("UPDATE usuarios SET login=?, senha=? WHERE id=?", (login, senha, row[0]))
                    else:
                        c.execute("INSERT INTO usuarios (login, senha, perfil) VALUES (?, ?, 'Professor')", (login, senha))
                        c.execute("UPDATE professores SET id_usuario=? WHERE id=?", (c.lastrowid, id_prof))
                conn.commit()
            return True, "Professor salvo com sucesso."
        except sqlite3.IntegrityError:
            return False, "Este nome de usuário já está em uso."

    def excluir_professor(self, id_prof):
        with self.conectar() as conn:
            if conn.execute("SELECT 1 FROM grade WHERE id_prof=?", (id_prof,)).fetchone():
                return False, "Não é possível excluir um professor com aulas atribuídas na grade."
            if conn.execute("SELECT 1 FROM turmas WHERE id_prof=?", (id_prof,)).fetchone():
                return False, "Não é possível excluir um professor vinculado a turmas."
            row = conn.execute("SELECT id_usuario FROM professores WHERE id=?", (id_prof,)).fetchone()
            conn.execute("DELETE FROM prof_indisponibilidade WHERE id_prof=?", (id_prof,))
            conn.execute("DELETE FROM prof_preferencias WHERE id_prof=?", (id_prof,))
            conn.execute("DELETE FROM professores WHERE id=?", (id_prof,))
            if row and row[0]:
                conn.execute("DELETE FROM usuarios WHERE id=?", (row[0],))
            return True, "Professor excluído."

    # --- TURMAS ---
    def listar_turmas_detalhado(self):
        with self.conectar() as conn:
            turmas = conn.execute("""
                SELECT t.id, d.id, d.nome, d.creditos, t.alunos, p.nome || ' ' || p.sobrenome
                FROM turmas t 
                JOIN disciplinas d ON t.id_disciplina = d.id 
                JOIN professores p ON t.id_prof = p.id
            """).fetchall()
            resultado = []
            for t_id, d_id, d_nome, d_cred, alunos, prof_nome in turmas:
                reqs = [r[0] for r in conn.execute("""
                    SELECT r.nome FROM recursos r
                    JOIN disciplina_recursos dr ON r.id = dr.id_recurso
                    WHERE dr.id_disciplina = ?
                """, (d_id,))]
                resultado.append((
                    t_id,
                    d_nome,
                    f"{d_cred} créditos ({d_cred} aulas/sem)",
                    f"{alunos} vagas",
                    prof_nome,
                    ", ".join(reqs) if reqs else "Nenhum"
                ))
            return resultado

    def listar_turmas_resumo(self):
        with self.conectar() as conn:
            return conn.execute("""
                SELECT t.id, d.nome, p.nome || ' ' || p.sobrenome, d.creditos
                FROM turmas t 
                JOIN disciplinas d ON t.id_disciplina = d.id
                JOIN professores p ON t.id_prof = p.id
            """).fetchall()

    def salvar_turma(self, id_disc, alunos, id_prof, id_turma=0):
        if alunos < 1:
            return False, "A quantidade de alunos deve ser maior que zero."
        with self.conectar() as conn:
            if id_turma == 0:
                conn.execute("INSERT INTO turmas (id_disciplina, alunos, id_prof) VALUES (?, ?, ?)", (id_disc, alunos, id_prof))
                return True, "Turma salva."

            matriculados = conn.execute("""
                SELECT COUNT(*) FROM matriculas m JOIN alunos a ON a.id = m.id_aluno WHERE m.id_turma=?
            """, (id_turma,)).fetchone()[0]
            anterior = conn.execute("SELECT alunos FROM turmas WHERE id=?", (id_turma,)).fetchone()
            if anterior and alunos < anterior[0] and alunos < matriculados:
                return False, f"A turma já tem {matriculados} aluno(s) matriculado(s)."

            antes = self._problemas_turma_na_grade(conn, id_turma)
            conn.execute("UPDATE turmas SET id_disciplina=?, alunos=?, id_prof=? WHERE id=?", (id_disc, alunos, id_prof, id_turma))
            conn.execute("UPDATE grade SET id_prof=? WHERE id_turma=?", (id_prof, id_turma))
            depois = self._problemas_turma_na_grade(conn, id_turma)

            # Recusa apenas problemas que a alteração criaria na grade oficial
            novos = [msg for chave, msg in depois.items() if chave not in antes]
            if novos:
                conn.rollback()
                return False, "A alteração conflita com a grade oficial:\n" + "\n".join(list(dict.fromkeys(novos))[:8])
            return True, "Turma salva."

    def _problemas_turma_na_grade(self, conn, id_turma):
        ctx = carregar_contexto(conn)
        grade = [
            {"id_turma": r[0], "id_sala": r[1], "id_prof": r[2], "id_horario": r[3]}
            for r in conn.execute("SELECT id_turma, id_sala, id_prof, id_horario FROM grade ORDER BY id")
        ]
        problemas = {}
        aulas = 0
        for i, aloc in enumerate(grade):
            if aloc["id_turma"] != id_turma:
                continue
            aulas += 1
            problemas.update(problemas_alocacao(ctx, aloc, grade[:i] + grade[i + 1:]))
        turma = ctx["turmas"].get(id_turma)
        if aulas and turma and aulas != turma["creditos"]:
            problemas[("carga", turma["creditos"])] = (
                f"A disciplina exige {turma['creditos']} aula(s), mas a grade tem {aulas}.")
        return problemas

    def obter_vinculos_turma(self, id_turma):
        with self.conectar() as conn:
            return conn.execute("SELECT id_disciplina, id_prof FROM turmas WHERE id=?", (id_turma,)).fetchone()

    def excluir_turma(self, id_turma):
        with self.conectar() as conn:
            if conn.execute("SELECT 1 FROM grade WHERE id_turma=?", (id_turma,)).fetchone():
                return False, "Não é possível excluir uma turma alocada na grade oficial."
            conn.execute("DELETE FROM matriculas WHERE id_turma=?", (id_turma,))
            conn.execute("DELETE FROM turmas WHERE id=?", (id_turma,))
            return True, "Turma excluída."

    # --- ALUNOS ---
    def listar_alunos(self):
        with self.conectar() as conn:
            return conn.execute("""
                SELECT a.id, a.matricula, a.nome, a.sobrenome, COALESCE(u.login, ''), COALESCE(u.senha, '')
                FROM alunos a
                LEFT JOIN usuarios u ON a.id_usuario = u.id
            """).fetchall()

    def listar_alunos_detalhado(self):
        with self.conectar() as conn:
            alunos = conn.execute("""
                SELECT a.id, a.matricula, a.nome, a.sobrenome, COALESCE(u.login, '-')
                FROM alunos a
                LEFT JOIN usuarios u ON a.id_usuario = u.id
            """).fetchall()
            resultado = []
            for a_id, mat, nome, sobrenome, login in alunos:
                rows = conn.execute("""
                    SELECT d.nome, d.creditos FROM matriculas m
                    JOIN turmas t ON m.id_turma = t.id
                    JOIN disciplinas d ON t.id_disciplina = d.id
                    WHERE m.id_aluno = ?
                """, (a_id,)).fetchall()
                total_cred = sum(r[1] for r in rows)
                discs = [f"{r[0]} ({r[1]} cr.)" for r in rows]
                resumo = f"[{total_cred} cr. totais] " + ", ".join(discs) if discs else "Nenhuma matrícula"
                resultado.append((
                    a_id,
                    mat,
                    f"{nome} {sobrenome}",
                    login,
                    resumo
                ))
            return resultado

    def salvar_aluno(self, matricula, nome, sobrenome, login, senha, id_aluno=0):
        try:
            with self.conectar() as conn:
                c = conn.cursor()
                if id_aluno == 0:
                    c.execute("INSERT INTO usuarios (login, senha, perfil) VALUES (?, ?, 'Aluno')", (login, senha))
                    id_user = c.lastrowid
                    if not matricula:
                        matricula = f"2026{id_user:04d}"
                    c.execute("INSERT INTO alunos (id_usuario, matricula, nome, sobrenome) VALUES (?, ?, ?, ?)",
                              (id_user, matricula, nome, sobrenome))
                else:
                    row = c.execute("SELECT id_usuario FROM alunos WHERE id=?", (id_aluno,)).fetchone()
                    c.execute("UPDATE alunos SET matricula=?, nome=?, sobrenome=? WHERE id=?",
                              (matricula, nome, sobrenome, id_aluno))
                    if row and row[0]:
                        c.execute("UPDATE usuarios SET login=?, senha=? WHERE id=?", (login, senha, row[0]))
                    else:
                        c.execute("INSERT INTO usuarios (login, senha, perfil) VALUES (?, ?, 'Aluno')", (login, senha))
                        c.execute("UPDATE alunos SET id_usuario=? WHERE id=?", (c.lastrowid, id_aluno))
                conn.commit()
            return True, "Aluno salvo com sucesso."
        except sqlite3.IntegrityError:
            return False, "Erro ao gravar: matrícula ou nome de usuário já existe."

    def excluir_aluno(self, id_aluno):
        with self.conectar() as conn:
            row = conn.execute("SELECT id_usuario FROM alunos WHERE id=?", (id_aluno,)).fetchone()
            conn.execute("DELETE FROM matriculas WHERE id_aluno=?", (id_aluno,))
            conn.execute("DELETE FROM alunos WHERE id=?", (id_aluno,))
            if row and row[0]:
                conn.execute("DELETE FROM usuarios WHERE id=?", (row[0],))

    # --- MATRÍCULAS ---
    def listar_matriculas(self):
        with self.conectar() as conn:
            return conn.execute("""
                SELECT m.id_aluno, m.id_turma, a.matricula, a.nome || ' ' || a.sobrenome,
                       d.nome || ' (' || d.creditos || ' cr.)', p.nome || ' ' || p.sobrenome
                FROM matriculas m 
                JOIN alunos a ON m.id_aluno = a.id
                JOIN turmas t ON m.id_turma = t.id
                JOIN disciplinas d ON t.id_disciplina = d.id
                JOIN professores p ON t.id_prof = p.id
            """).fetchall()

    def matricular_aluno(self, id_aluno, id_turma):
        try:
            with self.conectar() as conn:
                if conn.execute("SELECT 1 FROM matriculas WHERE id_aluno=? AND id_turma=?", (id_aluno, id_turma)).fetchone():
                    return False, "O aluno já está matriculado nesta turma."
                vagas = conn.execute("SELECT alunos FROM turmas WHERE id=?", (id_turma,)).fetchone()
                if not vagas:
                    return False, "Turma não encontrada."
                ocupadas = conn.execute("""
                    SELECT COUNT(*) FROM matriculas m JOIN alunos a ON a.id = m.id_aluno WHERE m.id_turma=?
                """, (id_turma,)).fetchone()[0]
                if ocupadas >= vagas[0]:
                    return False, "Não há vagas nesta turma."
                choque = conn.execute("""
                    SELECT h.dia_semana, h.hora_inicio, d.nome FROM grade nova
                    JOIN grade atual ON atual.id_horario = nova.id_horario
                    JOIN matriculas m ON m.id_turma = atual.id_turma AND m.id_aluno = ?
                    JOIN turmas t ON t.id = atual.id_turma
                    JOIN disciplinas d ON d.id = t.id_disciplina
                    JOIN horarios h ON h.id = atual.id_horario
                    WHERE nova.id_turma = ?
                """, (id_aluno, id_turma)).fetchone()
                if choque:
                    return False, f"Choque de horário com '{choque[2]}' ({choque[0]}, {choque[1]})."
                conn.execute("INSERT INTO matriculas (id_aluno, id_turma) VALUES (?, ?)", (id_aluno, id_turma))
            return True, "Matriculado."
        except sqlite3.IntegrityError:
            return False, "O aluno já está matriculado nesta turma."

    def remover_matricula(self, id_aluno, id_turma):
        with self.conectar() as conn:
            conn.execute("DELETE FROM matriculas WHERE id_aluno=? AND id_turma=?", (id_aluno, id_turma))

    # --- DISPONIBILIDADE DO PROFESSOR ---
    def obter_disponibilidade_completa_prof(self, prof_id):
        with self.conectar() as conn:
            horarios = conn.execute("SELECT id, dia_semana, hora_inicio, hora_fim FROM horarios").fetchall()
            bloqueados = {r[0] for r in conn.execute("SELECT id_horario FROM prof_indisponibilidade WHERE id_prof=?", (prof_id,))}
            preferidos = {r[0] for r in conn.execute("SELECT id_horario FROM prof_preferencias WHERE id_prof=?", (prof_id,))}
            return horarios, bloqueados, preferidos

    def salvar_disponibilidade_completa_prof(self, prof_id, ids_preferidos, ids_bloqueados):
        with self.conectar() as conn:
            ja_bloqueados = {r[0] for r in conn.execute(
                "SELECT id_horario FROM prof_indisponibilidade WHERE id_prof=?", (prof_id,))}
            com_aula = conn.execute("""
                SELECT h.id, h.dia_semana, h.hora_inicio FROM grade g
                JOIN horarios h ON h.id = g.id_horario WHERE g.id_prof=?
            """, (prof_id,)).fetchall()
            recusados = [f"{dia} {ini}" for h_id, dia, ini in com_aula
                         if h_id in ids_bloqueados and h_id not in ja_bloqueados]
            if recusados:
                return False, ("Você tem aula na grade oficial nestes horários:\n" + "\n".join(recusados) +
                               "\n\nPeça à coordenação para ajustar a grade antes de bloqueá-los.")

            conn.execute("DELETE FROM prof_indisponibilidade WHERE id_prof=?", (prof_id,))
            conn.execute("DELETE FROM prof_preferencias WHERE id_prof=?", (prof_id,))

            for h_id in ids_bloqueados:
                conn.execute("INSERT INTO prof_indisponibilidade (id_prof, id_horario) VALUES (?, ?)", (prof_id, h_id))

            for h_id in ids_preferidos:
                if h_id not in ids_bloqueados:
                    conn.execute("INSERT INTO prof_preferencias (id_prof, id_horario) VALUES (?, ?)", (prof_id, h_id))
            conn.commit()
        return True, "Preferências e indisponibilidades salvas com sucesso!"

    # --- MAPAS AUXILIARES PARA RASCUNHO ---
    def obter_mapas_rascunho(self):
        with self.conectar() as conn:
            turmas = {
                row[0]: f"{row[1]} ({row[2]} cr.)"
                for row in conn.execute("""
                    SELECT t.id, d.nome, d.creditos FROM turmas t
                    JOIN disciplinas d ON t.id_disciplina = d.id
                """)
            }
            salas = {
                row[0]: f"{row[1]} (Cap: {row[2]})"
                for row in conn.execute("SELECT id, numero, capacidade FROM salas")
            }
            profs = {
                row[0]: f"{row[1]} {row[2]}"
                for row in conn.execute("SELECT id, nome, sobrenome FROM professores")
            }
            horarios = {
                row[0]: f"{row[1]} ({row[2]} às {row[3]})"
                for row in conn.execute("SELECT id, dia_semana, hora_inicio, hora_fim FROM horarios")
            }
            prefs = set(conn.execute("SELECT id_prof, id_horario FROM prof_preferencias").fetchall())
            return turmas, salas, profs, horarios, prefs

    # --- GRADE OFICIAL (ORDENADA POR DIA E HORÁRIO) ---
    def consultar_grade_oficial(self, filtro_prof=None, filtro_aluno=None):
        query = """
            SELECT h.dia_semana, h.hora_inicio || ' às ' || h.hora_fim,
                   d.nome || ' (' || d.creditos || ' cr.)', s.numero, p.nome || ' ' || p.sobrenome
            FROM grade g
            JOIN turmas t ON g.id_turma = t.id
            JOIN disciplinas d ON t.id_disciplina = d.id
            JOIN salas s ON g.id_sala = s.id
            JOIN professores p ON g.id_prof = p.id
            JOIN horarios h ON g.id_horario = h.id
        """
        params = ()
        if filtro_prof:
            query += " WHERE p.id = ?"
            params = (filtro_prof,)
        elif filtro_aluno:
            query += " JOIN matriculas m ON m.id_turma = t.id WHERE m.id_aluno = ?"
            params = (filtro_aluno,)

        query += """
            ORDER BY CASE h.dia_semana
                WHEN 'Segunda-feira' THEN 1
                WHEN 'Terça-feira' THEN 2
                WHEN 'Quarta-feira' THEN 3
                WHEN 'Quinta-feira' THEN 4
                WHEN 'Sexta-feira' THEN 5
                ELSE 6
            END, h.hora_inicio
        """
        with self.conectar() as conn:
            return conn.execute(query, params).fetchall()
        
    def consultar_grade_matriz_aluno(self, id_aluno):
        with self.conectar() as conn:
            return conn.execute("""
                SELECT h.dia_semana, h.hora_inicio, h.hora_fim, d.nome, s.numero, p.nome || ' ' || p.sobrenome
                FROM grade g
                JOIN matriculas m ON m.id_turma = g.id_turma
                JOIN turmas t ON g.id_turma = t.id
                JOIN disciplinas d ON t.id_disciplina = d.id
                JOIN salas s ON g.id_sala = s.id
                JOIN professores p ON g.id_prof = p.id
                JOIN horarios h ON g.id_horario = h.id
                WHERE m.id_aluno = ?
            """, (id_aluno,)).fetchall()