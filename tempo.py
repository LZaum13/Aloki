"""Funções de horário usadas pelo banco e pelo motor."""
import re


def minutos(hora):
    """Converte 'H:MM' ou 'HH:MM' em minutos desde 00:00. Retorna None se for inválido."""
    m = re.fullmatch(r"([01]?[0-9]|2[0-3]):([0-5][0-9])", str(hora).strip())
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def formatar(total):
    return f"{total // 60:02d}:{total % 60:02d}"
