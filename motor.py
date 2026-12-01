class MotorAlocacao:
    def __init__(self, db):
        self.db = db
        self.grade_rascunho = []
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
        if hora_inicio < "12:00":
            return "Manhã"
        elif hora_inicio < "18:00":
            return "Tarde"
        return "Noite"

    def gerar_grade_rascunho(self):
        self.grade_rascunho.clear()
        self.score_qualidade = 0.0

        with self.db.conectar() as conn:
            c = conn.cursor()
            c.execute("""
                SELECT t.id, t.id_disciplina, t.alunos, t.id_prof, d.nome, d.creditos, p.nome || ' ' || p.sobrenome
                FROM turmas t
                JOIN disciplinas d ON t.id_disciplina = d.id
                JOIN professores p ON t.id_prof = p.id
                ORDER BY d.creditos DESC, t.alunos DESC
            """)
            turmas = c.fetchall()

            c.execute("SELECT id, capacidade FROM salas ORDER BY capacidade ASC")
            salas = c.fetchall()

            c.execute("SELECT id, dia_semana, hora_inicio, hora_fim FROM horarios ORDER BY hora_inicio ASC")
            horarios_raw = c.fetchall()

            c.execute("SELECT id_prof, id_horario FROM prof_indisponibilidade")
            indisp = set(c.fetchall())

            c.execute("SELECT id_prof, id_horario FROM prof_preferencias")
            prefs = set(c.fetchall())
            profs_com_pref = {p_id for p_id, _ in prefs}

            c.execute("SELECT id_sala, id_recurso FROM sala_recursos")
            recursos_das_salas = {}
            for s, r in c.fetchall():
                recursos_das_salas.setdefault(s, set()).add(r)

            c.execute("SELECT id_disciplina, id_recurso FROM disciplina_recursos")
            recursos_das_disciplinas = {}
            for d, r in c.fetchall():
                recursos_das_disciplinas.setdefault(d, set()).add(r)

            if not turmas or not salas or not horarios_raw:
                return False, "Dados insuficientes (cadastre turmas, salas e horários antes de gerar)."

            # Agrupa horários consecutivos por (Dia, Turno) para nunca cruzar almoço/jantar
            grupos_turno = {}
            for h_id, dia, h_ini, h_fim in horarios_raw:
                turno = self._identificar_turno(h_ini)
                grupos_turno.setdefault((dia, turno), []).append((h_id, h_ini, h_fim))

            score_total = 0
            alocacoes_feitas = 0

            for turma_id, disc_id, alunos, prof_id, disc_nome, creditos, prof_nome in turmas:
                recursos_necessarios = recursos_das_disciplinas.get(disc_id, set())

                salas_compativeis = [
                    sala_id for sala_id, capacidade in salas
                    if capacidade >= alunos and recursos_necessarios.issubset(recursos_das_salas.get(sala_id, set()))
                ]

                if not salas_compativeis:
                    self.grade_rascunho.clear()
                    return False, (
                        f"Falha ao alocar '{disc_nome}' ({creditos} cr., Prof. {prof_nome}, {alunos} alunos): "
                        "nenhuma sala atende à capacidade e aos recursos exigidos."
                    )

                blocos = self._decompor_creditos(creditos)
                dias_usados_turma = set()
                sala_preferida_turma = None

                for idx_bloco, tam_bloco in enumerate(blocos, start=1):
                    candidatos = []

                    for (dia, turno), lista_h in grupos_turno.items():
                        if len(lista_h) < tam_bloco:
                            continue

                        for i in range(len(lista_h) - tam_bloco + 1):
                            janela_ids = [lista_h[k][0] for k in range(i, i + tam_bloco)]

                            # Checa se o professor está livre em todos os períodos do bloco
                            if any((prof_id, h_id) in indisp for h_id in janela_ids):
                                continue
                            if any(self._checar_prof_ocupado(h_id, prof_id) for h_id in janela_ids):
                                continue

                            # Ordena salas dando prioridade à mesma sala já usada pela turma na semana
                            salas_ordenadas = sorted(
                                salas_compativeis,
                                key=lambda s_id: 0 if s_id == sala_preferida_turma else 1
                            )

                            for sala_id in salas_ordenadas:
                                if all(not self._checar_sala_ocupada(h_id, sala_id) for h_id in janela_ids):
                                    qtd_prefs = sum(1 for h_id in janela_ids if (prof_id, h_id) in prefs)
                                    # Prioridade: 1º dia diferente na semana, 2º mesma sala, 3º preferências do prof
                                    custo = (
                                        1 if dia in dias_usados_turma else 0,
                                        0 if sala_id == sala_preferida_turma else 1,
                                        -qtd_prefs
                                    )
                                    candidatos.append((custo, dia, sala_id, janela_ids))
                                    break

                    if not candidatos:
                        self.grade_rascunho.clear()
                        return False, (
                            f"Falha ao alocar o {idx_bloco}º encontro de '{disc_nome}' "
                            f"({creditos} créditos, Prof. {prof_nome}): não há {tam_bloco} horário(s) "
                            "consecutivo(s) livre(s) para o professor e sala compatível."
                        )

                    candidatos.sort(key=lambda item: item[0])
                    _, dia_escolhido, sala_escolhida, janela_escolhida = candidatos[0]

                    dias_usados_turma.add(dia_escolhido)
                    if sala_preferida_turma is None:
                        sala_preferida_turma = sala_escolhida

                    for h_id in janela_escolhida:
                        self.grade_rascunho.append({
                            "id_turma": turma_id,
                            "id_sala": sala_escolhida,
                            "id_prof": prof_id,
                            "id_horario": h_id
                        })
                        if prof_id not in profs_com_pref or (prof_id, h_id) in prefs:
                            score_total += 1
                        alocacoes_feitas += 1

            if alocacoes_feitas > 0:
                self.score_qualidade = round((score_total / alocacoes_feitas) * 100, 2)

            return True, (
                f"Rascunho gerado! {alocacoes_feitas} aulas semanais alocadas | "
                f"Qualidade: {self.score_qualidade}%"
            )

    def _checar_prof_ocupado(self, id_horario, id_prof):
        return any(a["id_horario"] == id_horario and a["id_prof"] == id_prof for a in self.grade_rascunho)

    def _checar_sala_ocupada(self, id_horario, id_sala):
        return any(a["id_horario"] == id_horario and a["id_sala"] == id_sala for a in self.grade_rascunho)

    def _checar_conflito_memoria(self, id_horario, id_sala, id_prof):
        return self._checar_sala_ocupada(id_horario, id_sala) or self._checar_prof_ocupado(id_horario, id_prof)

    def salvar_grade_definitiva(self):
        if not self.grade_rascunho:
            return False, "Não há grade para salvar."
        with self.db.conectar() as conn:
            c = conn.cursor()
            c.execute("DELETE FROM grade")
            for aloc in self.grade_rascunho:
                c.execute(
                    "INSERT INTO grade (id_turma, id_sala, id_prof, id_horario) VALUES (?, ?, ?, ?)",
                    (aloc["id_turma"], aloc["id_sala"], aloc["id_prof"], aloc["id_horario"])
                )
            conn.commit()
        return True, "Grade validada e salva no banco com sucesso!"