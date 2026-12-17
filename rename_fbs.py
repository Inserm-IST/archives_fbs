import os
import unidecode

SKIP = {"env-test", "__pycache__"}

SHORTEN = {
    # Dossiers racine SIP1
    "01_Correspondance_generale" : "1CG",
    "02_Activites_enseignement" : "2AE",
    "03_Relations_Responsabilites_academiques_institutionnelles": "3RRAI",
    "04_Activites_scientifiques" : "4AS",
    "05_Entretiens_presse" : "5EP",
    "06_Prix_Distinctions_honorifiques" : "6PDH",
    "Fonds_d_archives_electroniques_de_Francoise_Barre-Sinoussi_biologiste_virologue": "Fonds_FBS",
    # Dossiers racine SIP2
    "Colloques_seminaires_conferences": "CSC", 
    # Dossiers racine SIP3
    "IAS_Conferences": "IAS_C",
    # Dossiers racine IAS_C
    "00-IAS-Documents 2010" : "00-2010_Documents", 
    "07_2011_IAS_Rome" : "07-2011-Rome", 
    "07_2011_IAS_Rome_Diapositives" : "07_2011_Rome_Diapositives",
    "07_2012_IAS_AIDS_WashingtonDC" : "07_2012_AIDS_WashingtonDC",
    "10_2013_AIDS2014 _PC-CCC Sydney" : "10_2013_AIDS2014_PC-CCC Sydney",
    "11_2011_IAS_Conference_ Kampala_Draft " : "11_2011_Kampala_Draft", 
    "11_2011_IAS_GC_Kampala_Ouganda" : "11_2011_GC_Kampala_Ouganda",
    "12_2012_IAS_St_Marteen" : "12_2012_St_Marteen", 
    "12_2013_IAS_GC_Retreat" : "12_2013_GC_Retreat",
    "2008_2011_IAS_Conferences_Diapositives" : "2008_2011_Diapositives",
    "2008_2011_IAS_Conferences_Diapositives" : "2008_2011_Diapositives",
    "2009_Conference_IAS_CapeTown_Cuba" : "2009_CapeTown_Cuba", 
    "2011_IAS_HIV Cure_CROI_Boston" : "2011_HIV_Cure_CROI_Boston",
    "2011_IAS_HIVCure_Conference_Diaposiives_SanMarteen_Washington":"2011_HIVCure_Conference_Diaposiives_SanMarteen_Washington",
    "2013_IAS_conferences" : "2013_conferences", 
    "2013_IAS_Symposium" : "2013_Symposium", 
    "IAS 2007 Sydney" : "2007_Sydney", 
    "IAS_Conference_HIV_Pathogenesis_Treatment" : "HIV_Pathogenesis_Treatment", 
    
    # Global
    "Institutions_Francaises": "instit_FR",
    "Collaborations_internationales": "Collab_intl",
    "Institutions_internationales": "Instit_Intl",
    "Commission_europeenne": "Comm_Euro",
    "Strategie_Recherche04": "Strat_Rech",
    "FBS-RIIP_Principaux_Documents_2001-2005_copie": "FBS-RIIP_Main_Docs_2001-2005",
    "Colloques_seminaires_conferences": "Coll_semin_conf",
    "Dominique_Dormont_International_Conferences": "DomDormont_Intl_Conf",
    

}

def format_name(name):
    """Formate un NOM de dossier (pas un chemin complet)."""
    new = unidecode.unidecode(name)
    for char in ["' ", "'", ', ', ',', '. ', '.', '° ', '°', '__', ' ']:
        new = new.replace(char, '_')
    for long, short in SHORTEN.items():
        new = new.replace(long, short)
    return new

paths_formatted = 0

def rename_subfolders(root_path):
    global paths_formatted
    for name in os.listdir(root_path):
        if name in SKIP or name.startswith('.'):
            continue
        full_path = os.path.join(root_path, name)
        if not os.path.isdir(full_path):
            continue
        new_name = format_name(name)
        new_path = os.path.join(root_path, new_name)
        if new_name != name:
            if os.path.exists(new_path):
                print(f"IGNORÉ (existe déjà) : {full_path}")
                new_path = full_path
            else:
                os.rename(full_path, new_path)
                paths_formatted += 1
        rename_subfolders(new_path)

rename_subfolders('.')
print(f"{paths_formatted} dossiers renommés")