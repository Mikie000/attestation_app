"""Регистрационный номер решения комиссии по классификатору раздела 1.10.

Структура (16 знаков): ПП ДДД В ГГГГ Т NNNNN
ПП - код подразделения, ДДД - код должности, В - вид аттестации,
ГГГГ - год, Т - тип решения, NNNNN - порядковый номер в году.
"""


def make_number(dep_id, pos_id, at_type, year, dc_type, seq):
    if not 1 <= seq <= 99999:
        raise ValueError('Порядковый номер вне диапазона 00001-99999')
    return f'{dep_id:02d}{pos_id:03d}{at_type:1d}{year:04d}{dc_type:1d}{seq:05d}'


def parse_number(code):
    return {'dep_id': int(code[0:2]), 'pos_id': int(code[2:5]),
            'at_type': int(code[5]), 'year': int(code[6:10]),
            'dc_type': int(code[10]), 'seq': int(code[11:16])}
