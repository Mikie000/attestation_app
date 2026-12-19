"""Расчет итогового балла и типа решения (алгоритм раздела 1.9)."""


def calc_decision(scores, weights):
    """Итоговый балл и тип решения: 1, 2 или 3."""
    total = 0
    for i in range(len(scores)):
        total += scores[i] * weights[i]
    total = round(total / sum(weights), 2)
    if total >= 4:
        return total, 1   # соответствует
    elif total >= 3:
        return total, 2   # требуется обучение
    else:
        return total, 3   # не соответствует


DECISION_NAMES = {1: 'Соответствует должности',
                  2: 'Требуется обучение',
                  3: 'Не соответствует должности'}
