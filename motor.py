import time

from tempo import minutos

# Maior pausa (em minutos) entre dois períodos para ainda serem considerados consecutivos
INTERVALO_MAXIMO = 20
# Tempo máximo de busca antes de desistir de uma combinação
LIMITE_BUSCA_SEGUNDOS = 10


def carregar_contexto(conn):
    """Lê do banco tudo o que é necessário para montar e validar uma grade."""
    turmas = {
        row[0]: {"disc": row[1], "alunos": row[2], "prof": row[3], "nome": row[4],
                 "creditos": row[5], "prof_nome": row[6]}
        for row in conn.execute("""
            SELECT t.id, t.id_disciplina, t.alunos, t.id_prof, d.nome, d.creditos, p.nome || ' ' || p.sobrenome
            FROM turmas t
            JOIN disciplinas d ON t.id_disciplina = d.id
            JOIN professores p ON t.id_prof = p.id
            ORDER BY d.creditos DESC, t.alunos DESC
        """)
    }
    recursos_sala, recursos_disc = {}, {}
    for s, r in conn.execute("SELECT id_sala, id_recurso FROM sala_recursos"):
        recursos_sala.setdefault(s, set()).add(r)
    for d, r in conn.execute("SELECT id_disciplina, id_recurso FROM disciplina_recursos"):
        recursos_disc.setdefault(d, set()).add(r)

    # Turmas que compartilham pelo menos um aluno não podem ocupar o mesmo horário
    conflitos = {}
    for a, b in conn.execute("""
        SELECT m1.id_turma, m2.id_turma FROM matriculas m1
        JOIN matriculas m2 ON m1.id_aluno = m2.id_aluno AND m1.id_turma <> m2.id_turma
        JOIN alunos a ON a.id = m1.id_aluno
    """):
        conflitos.setdefault(a, set()).add(b)

    return {
        "turmas": turmas,
        "salas": dict(conn.execute("SELECT id, capacidade FROM salas ORDER BY capacidade ASC")),
        "horarios": {row[0]: row[1:] for row in conn.execute(
            "SELECT id, dia_semana, hora_inicio, hora_fim FROM horarios ORDER BY hora_inicio ASC, id")},
        "indisp": set(conn.execute("SELECT id_prof, id_horario FROM prof_indisponibilidade")),
        "prefs": set(conn.execute("SELECT id_prof, id_horario FROM prof_preferencias")),
        "recursos_sala": recursos_sala,
        "recursos_disc": recursos_disc,
        "conflitos": conflitos,
    }


def sala_atende(ctx, id_sala, turma):
    return (ctx["salas"][id_sala] >= turma["alunos"]
            and ctx["recursos_disc"].get(turma["disc"], set()) <= ctx["recursos_sala"].get(id_sala, set()))


def problemas_alocacao(ctx, aloc, outras):
    """Lista de (chave, mensagem) com tudo o que torna a aula inválida diante das demais."""
    t_id, s_id, p_id, h_id = (aloc[k] for k in ("id_turma", "id_sala", "id_prof", "id_horario"))
    turma = ctx["turmas"].get(t_id)
    if turma is None or s_id not in ctx["salas"] or h_id not in ctx["horarios"]:
        return [(("inexistente", t_id, s_id, h_id),
                 "A turma, a sala ou o horário desta aula não existe mais.")]

    dia, ini, fim = ctx["horarios"][h_id]
    quando = f"{dia} {ini} às {fim}"
    nome = turma["nome"]
    problemas = []

    if turma["prof"] != p_id:
        problemas.append((("troca_prof", t_id, p_id), f"O professor de '{nome}' foi alterado."))
    if (p_id, h_id) in ctx["indisp"]:
        problemas.append((("indisp", p_id, h_id), f"O professor de '{nome}' está indisponível em {quando}."))
    if ctx["salas"][s_id] < turma["alunos"]:
        problemas.append((("capacidade", t_id, s_id),
                          f"A sala não comporta os {turma['alunos']} alunos de '{nome}'."))
    if not ctx["recursos_disc"].get(turma["disc"], set()) <= ctx["recursos_sala"].get(s_id, set()):
        problemas.append((("recursos", t_id, s_id), f"A sala não tem os recursos exigidos por '{nome}'."))

    for outra in outras:
        if outra["id_horario"] != h_id:
            continue
        o_id = outra["id_turma"]
        if outra["id_prof"] == p_id:
            problemas.append((("prof", p_id, h_id), f"Professor já ocupado em {quando}."))
        if outra["id_sala"] == s_id:
            problemas.append((("sala", s_id, h_id), f"Sala já ocupada em {quando}."))
        if o_id == t_id:
            problemas.append((("turma", t_id, h_id), f"A turma '{nome}' já tem aula em {quando}."))
        elif o_id in ctx["conflitos"].get(t_id, set()):
            problemas.append((("aluno", t_id, o_id, h_id), f"Há aluno com duas aulas em {quando}."))
    return problemas


class MotorAlocacao:
    def __init__(self, db):
        self.db = db
        self.grade_rascunho = []
        self.score_qualidade = 0.0

    def limpar_rascunho(self):
        self.grade_rascunho.clear()
        self.score_qualidade = 0.0

    def _decompor_creditos(self, creditos):
        """Quebra os créditos em encontros semanais equilibrados (preferencialmente geminados de 2 aulas)."""
        blocos = []
        restante = max(1, int(creditos))
        while restante > 0:
            if restante >= 2:
                blocos.append(2)
                restante -= 2
            else:
                blocos.append(1)
                restante -= 1
        return blocos

    def _identificar_turno(self, hora_inicio):
        inicio = minutos(hora_inicio)
        if inicio is not None and inicio < 12 * 60:
            return "Manhã"
        if inicio is not None and inicio < 18 * 60:
            return "Tarde"
        return "Noite"

    def _montar_janelas(self, ctx, tamanho):
        """Sequências de períodos realmente consecutivos, no mesmo dia e turno."""
        grupos = {}
        for h_id, (dia, ini, fim) in ctx["horarios"].items():
            inicio, termino = minutos(ini), minutos(fim)
            if inicio is None or termino is None or termino <= inicio:
                continue
            grupos.setdefault((dia, self._identificar_turno(ini)), []).append((inicio, termino, h_id))

        janelas = []
        for (dia, _), periodos in grupos.items():
            periodos.sort()
            for i in range(len(periodos) - tamanho + 1):
                trecho = periodos[i:i + tamanho]
                if all(0 <= b[0] - a[1] <= INTERVALO_MAXIMO for a, b in zip(trecho, trecho[1:])):
                    janelas.append((dia, tuple(p[2] for p in trecho)))
        return janelas

    def gerar_grade_rascunho(self):
        self.limpar_rascunho()
        with self.db.conectar() as conn:
            ctx = carregar_contexto(conn)

        turmas = ctx["turmas"]
        if not turmas or not ctx["salas"] or not ctx["horarios"]:
            return False, "Dados insuficientes (cadastre turmas, salas e horários antes de gerar)."

        # Cada bloco é um encontro a alocar, com todas as opções possíveis de (dia, sala, horários)
        blocos, dominios = [], {}
        janelas_por_tamanho = {}
        for t_id, turma in turmas.items():
            salas = [s for s in ctx["salas"] if sala_atende(ctx, s, turma)]
            if not salas:
                return False, (
                    f"Falha ao alocar '{turma['nome']}' ({turma['creditos']} cr., Prof. {turma['prof_nome']}, "
                    f"{turma['alunos']} alunos): nenhuma sala atende à capacidade e aos recursos exigidos."
                )
            for idx, tamanho in enumerate(self._decompor_creditos(turma["creditos"]), start=1):
                if tamanho not in janelas_por_tamanho:
                    janelas_por_tamanho[tamanho] = self._montar_janelas(ctx, tamanho)
                opcoes = [
                    (dia, sala, frozenset(janela), janela)
                    for dia, janela in janelas_por_tamanho[tamanho]
                    if not any((turma["prof"], h) in ctx["indisp"] for h in janela)
                    for sala in salas
                ]
                dominios[len(blocos)] = opcoes
                blocos.append((t_id, idx, tamanho))
                if not opcoes:
                    return False, self._mensagem_falha(ctx, blocos[-1])

        # Falha rápida: professor com mais aulas do que horários livres
        carga = {}
        for t_id, _, tamanho in blocos:
            prof = turmas[t_id]["prof"]
            carga[prof] = carga.get(prof, 0) + tamanho
        for turma in turmas.values():
            prof = turma["prof"]
            livres = sum(1 for h in ctx["horarios"] if (prof, h) not in ctx["indisp"])
            if carga[prof] > livres:
                return False, (f"Prof. {turma['prof_nome']} tem {carga[prof]} aulas semanais, "
                               f"mas apenas {livres} horários disponíveis.")

        escolhas, erro = self._buscar(ctx, blocos, dominios)
        if erro:
            return False, erro

        for i in sorted(escolhas):
            t_id = blocos[i][0]
            _, sala, _, janela = escolhas[i]
            for h_id in janela:
                self.grade_rascunho.append({
                    "id_turma": t_id,
                    "id_sala": sala,
                    "id_prof": turmas[t_id]["prof"],
                    "id_horario": h_id
                })

        profs_com_pref = {p for p, _ in ctx["prefs"]}
        atendidas = sum(
            1 for a in self.grade_rascunho
            if a["id_prof"] not in profs_com_pref or (a["id_prof"], a["id_horario"]) in ctx["prefs"]
        )
        total = len(self.grade_rascunho)
        self.score_qualidade = round(atendidas / total * 100, 2)
        return True, f"Rascunho gerado! {total} aulas semanais alocadas | Qualidade: {self.score_qualidade}%"

    def _buscar(self, ctx, blocos, dominios):
        """Busca com retrocesso: aloca primeiro o bloco com menos opções e desfaz escolhas sem saída."""
        turmas = ctx["turmas"]
        escolhas = {}
        falhas = {}
        prazo = time.monotonic() + LIMITE_BUSCA_SEGUNDOS

        def ordenar(i, pendentes):
            t_id = blocos[i][0]
            prof = turmas[t_id]["prof"]
            da_turma = [escolhas[j] for j in sorted(escolhas) if blocos[j][0] == t_id]
            dias = {e[0] for e in da_turma}
            sala_pref = da_turma[0][1] if da_turma else None
            # Prioridade: 1º dia diferente na semana, 2º mesma sala, 3º preferências do prof
            return iter(sorted(pendentes[i], key=lambda o: (
                o[0] in dias,
                o[1] != sala_pref,
                -sum((prof, h) in ctx["prefs"] for h in o[3])
            )))

        def abrir_nivel(pendentes):
            i = min(pendentes, key=lambda k: (len(pendentes[k]), k))
            return i, ordenar(i, pendentes), pendentes

        pilha = [abrir_nivel(dominios)]
        while pilha:
            i, opcoes, pendentes = pilha[-1]
            escolhas.pop(i, None)
            opcao = next(opcoes, None)
            if opcao is None:
                pilha.pop()
                continue
            if time.monotonic() > prazo:
                break

            t_id = blocos[i][0]
            prof = turmas[t_id]["prof"]
            conflitantes = ctx["conflitos"].get(t_id, set())
            restantes = {}
            for j, dominio in pendentes.items():
                if j == i:
                    continue
                o_id = blocos[j][0]
                disputa = (o_id == t_id or turmas[o_id]["prof"] == prof or o_id in conflitantes)
                livres = [o for o in dominio
                          if o[2].isdisjoint(opcao[2]) or not (disputa or o[1] == opcao[1])]
                if not livres:
                    falhas[j] = falhas.get(j, 0) + 1
                    break
                restantes[j] = livres
            else:
                escolhas[i] = opcao
                if not restantes:
                    return escolhas, None
                pilha.append(abrir_nivel(restantes))

        pior = max(falhas, key=falhas.get) if falhas else 0
        mensagem = self._mensagem_falha(ctx, blocos[pior])
        if pilha:
            mensagem += f" (Busca interrompida após {LIMITE_BUSCA_SEGUNDOS}s; pode existir uma solução.)"
        return None, mensagem

    def _mensagem_falha(self, ctx, bloco):
        t_id, idx, tamanho = bloco
        turma = ctx["turmas"][t_id]
        return (
            f"Falha ao alocar o {idx}º encontro de '{turma['nome']}' "
            f"({turma['creditos']} créditos, Prof. {turma['prof_nome']}): não foi possível encontrar "
            f"{tamanho} horário(s) consecutivo(s) livre(s) para professor, alunos e sala compatível."
        )

    def validar_ajuste(self, indice, id_horario, id_sala):
        """Retorna a mensagem de erro do ajuste manual, ou None se ele for válido."""
        nova = dict(self.grade_rascunho[indice], id_horario=id_horario, id_sala=id_sala)
        outras = [a for i, a in enumerate(self.grade_rascunho) if i != indice]
        with self.db.conectar() as conn:
            problemas = problemas_alocacao(carregar_contexto(conn), nova, outras)
        return "\n".join(dict.fromkeys(m for _, m in problemas)) or None

    def validar_grade(self, ctx):
        """Confere o rascunho inteiro contra os dados atuais do banco."""
        mensagens = []
        for i, aloc in enumerate(self.grade_rascunho):
            mensagens += [m for _, m in problemas_alocacao(ctx, aloc, self.grade_rascunho[:i])]
        for t_id, turma in ctx["turmas"].items():
            aulas = sum(a["id_turma"] == t_id for a in self.grade_rascunho)
            esperado = max(1, int(turma["creditos"]))
            if aulas != esperado:
                mensagens.append(f"'{turma['nome']}' tem {aulas} aula(s) no rascunho, mas precisa de {esperado}.")
        return list(dict.fromkeys(mensagens))

    def salvar_grade_definitiva(self):
        if not self.grade_rascunho:
            return False, "Não há grade para salvar."
        with self.db.conectar() as conn:
            erros = self.validar_grade(carregar_contexto(conn))
            if erros:
                resumo = "\n".join(erros[:8])
                if len(erros) > 8:
                    resumo += f"\n... e mais {len(erros) - 8} problema(s)."
                return False, f"A grade não foi gravada:\n{resumo}\n\nCorrija ou gere um novo rascunho."
            c = conn.cursor()
            c.execute("DELETE FROM grade")
            for aloc in self.grade_rascunho:
                c.execute(
                    "INSERT INTO grade (id_turma, id_sala, id_prof, id_horario) VALUES (?, ?, ?, ?)",
                    (aloc["id_turma"], aloc["id_sala"], aloc["id_prof"], aloc["id_horario"])
                )
            conn.commit()
        return True, "Grade validada e salva no banco com sucesso!"
