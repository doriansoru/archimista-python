"""Formati usati al posto di quelli italiani di Django.

I campi data del browser (<input type="date">) capiscono solo il formato ISO: se non è il primo,
le date già registrate non si vedono nella maschera e al salvataggio si perdono.
"""
DATE_INPUT_FORMATS = ['%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y']
DATETIME_INPUT_FORMATS = ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%d/%m/%Y %H:%M:%S', '%d/%m/%Y %H:%M']
# come nei file esportati, e senza sorprese nei campi numerici
DECIMAL_SEPARATOR = '.'
THOUSAND_SEPARATOR = ''
