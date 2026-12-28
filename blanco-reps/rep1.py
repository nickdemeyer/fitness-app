#checkdate validator
from datetime import datetime
#functie naam
#if statement
#return

def check_date(data):
    if type(data) is not str or data is not datetime.strptime("%d-%m-%Y"):
        return "No valid date input"
    return None

#bij "is not datetime.strptime("%d-%m-%Y")" klopt niet omdat je dit niet kan vergelijken bij een geldige tekst krijg ik een datumobject en bij een ongeldige tekst een foutmelding ValueError
def check_date(data):
    if type(data) is not str:
        return "No valid date"
    try:
        datetime.strptime(data, "%d-%m-%Y")
    except ValueError:
        return "No valid date input"
    return None