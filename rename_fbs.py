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
    # Dossiers 07_2011_IAS_Rome 
    "IAS 2011-Rome Docs" : "Docs",
    "Slides-IAS 2011@Rome" : "Slides",
    # Dossier IAS 2011-Rome Docs
    "0-IAS-Infos and docs for Rome-FBS" : "infos_docs",
    "00-IAS 20011 @Rome 14-15.07" : "14-15-07", 
    "000-IAS-2011-Documents HIV Cure Rome" : "documents_hiv_cure", 
    "1-IAS-E.Lundstrom-GC meeting Rome-Agenda-Docs-Final" : "e_lundstrom_agenda_docs",
    "2-IAS-E.Lundstrom-IAS Member meeting 2011-Rome-FBS talk July 19" : "e_lundstrom_talk",
    "3-IAS-AIDS 2012 @Rome" : "aids_2012", 
    "4-IAS-2011-Rome-Satellites-Docs 29.06.11" : "docs_29-06-11",
    "5-IAS-Rome-IAS 2013 CCC n°1" : "2013_ccc_1", 
    "Act Up-Pauline Londeix Lancet on Investment" : "actup_londeix_lancet", 
    "P.Debre-Reunion 5% GF-Asie Rome" : "debre_reunion_5_gf_asie", 
    # Dossier 0-IAS-Infos and docs for Rome-FBS
    "IAS-MC.Penicaud-HIV Cure-Final agenda-docs for AB Rome" : "penicaud_hiv_cure_agenda_docs_ab", 
    "IAS-MC.Penicaud-HIV Cure-Final agenda-docs for ISWG Rome" : "penicaud_hiv_cure_agenda_docs_iswg", 
    # Dossier 00-IAS 20011 @Rome 14-15.07
    "IAS 2011-Last CCC 6 meeting@Rome" : "ccc_6_meeting", 
    "IAS 2011-MC.Penicaud-HIV Cure-AmFar Satelite@Rome last_speaker_info" : "penicaud_hiv_cure_amfar_satellite",
    "IAS 2011-NAM @Rome" : "nam",
    "IAS 2011-MC.Penicaud-HIV Cure-Docs for TC July 15,2011" : "penicaud_hiv_cure_docs_tc_15-07-2011",
    "IAS-O.Rescaniere-HIV Cure-Consult.forms FBS" : "rescaniere_hiv_cure_consult_forms",
    "J.Montaner-Tasp Report and Planned Briefing@ IAS Rome" : "montaner_tasp_report_briefing",
    # Dossier 000-IAS-2011-Documents HIV Cure Rome
    "IAS-B.Audoin-HIV CURE-TC prep. AB" : "audoin_tc_prep_ab",
    "IAS-HIV Cure Strategy Documents-FBS to revised for June 24" : "strategy_docs_revised_24-06",
    "IAS-HIV Cure Strategy Documents for FBS to read" : "strategy_docs",
    "IAS-M.Penicaud-HIV Cure-Agenda and AB actions" : "penicaude_agenda_ab_actions",
    "IAS-M.Penicaud-HIV Cure List Consultants" : "penicaud_list_consultants",
    "IAS-M.Penicaud-HIV Cure-AB TC 01.07.11" : "penicaud_ab_tc_01-07-11",
    "IAS-M.Penicaud-HIV Cure-AB TC Report-Actions pts, july 1, 2011" : "penicaud_ab_tc_report_01-07-2011",
    "IAS-M.Penicaud-HIV Cure-Rome Agenda" : "penicaud_rome_agenda",
    "IAS-M.Penicaud-HIV Cure-AB TC AB Documents-July 2011" : "penicaud_ab_tc_documents_01-07-2011",
    "IAS-SCOTT & MC.Penicaud--HIV Cure Document for TC june 29" : "scott_penicaud_tc_29-06-11",
    "IAS-SCOTT-HIV Cure-Draft Priorities documents" : "scott_priorities_docs", 
    "IAS-Special AIDS journal issue-mostly HIV Cure july 2011" : "special_aids_journal_issue",
    # Dossier 1-IAS-E.Lundstrom-GC meeting Rome-Agenda-Docs-Final
    "Folder_GC" : "folder_gc",
    # Dossier 3-IAS-AIDS 2012 @Rome
    "IAS-B.Kadasia-Nomination AIDS 2012 CCC for Regional WG" : "kadasia_nomination_ccc_regional_wg",
    # Dossier4-IAS-2011-Rome-Satellites-Docs 29.06.1
    "B.Autran-IAS 2011-Rome Satellite HIV Pathogenesis-Final documents" : "autran_pathogenesis_final_docs",
    "IAS-Rome 2011-AmFar-Slides Sessions HIV Cure" : "amfar_slides",
    # Dossier Slides-IAS 2011@Rome
    "FBS-IAS 2011-Rome Slides" : "fbs_slides", 
    "IAS 2011-Rome Slides" : "slides",
    # Dossier FBS-IAS 2011-Rome Slides
    "14-1-FBS-Slides CNIHR Rome 2011" : "14-1_slides_cnihr",
    "14-2-FBS-Slides New Concepts in immunopathogenesis" : "14-2_slides_immunopathogenesis",
    "14-3-FBS-IAS Session 30 years-T.Fauci": "14-3_slides_fauci", 
    "14-4-FBS-IAS Members Meeting" : "14-4_members_meeting",
    # Dossier 14-2-FBS-Slides New Concepts in immunopathogenesis
    "Discussants" : "discussants",
    "FBS-Slides New Concepts Closing" : "closing_slides",  
    "Speakers" : "speakers",
    # Dossier 14-3-FBS-IAS Session 30 years-T.Fauci
    "FBS-Advancement of HIV research" : "advancement_hiv_research",
    # Dossier IAS 2011-Rome Slides
    "Global access-financial crisis" : "global_access_financial_crisis",
    "HAART Complications" : "haart_complications",
    "HIV Cure" : "hiv_cure",
    "HIV2 model" : "hiv2_model",
    "Inflammation Activation" : "inflammation_activation",
    "Models of protection" : "models_protection",
    "Operational research" : "operational_research",
    "PMTCT" : "pmtct",
    "Plenary preventive tools" : "plenary_preventive_tools",
    "Reservoirs and Mechanisms disease progression" : "reservoirs_mechanisms_disease_progression",
    "TasP" : "tasp",
    "Vaccines" : "vaccines",
    # Dossier 07_2011_IAS_Rome_Diapositives
    "Photos" : "photos",
    "Slides ppt version" : "slides_ppt_version",
    "Slides pptx version" : "slides_pptx_version",
    # Dossier Slides ppt version
    "IAS 2011-Closing Rapporteur Reports" : "closing_rapporteur_reports",
    # Dossier 07_2012_IAS_AIDS_WashingtonDC
    "0-FBS-IAS-AIDS 2012 preconference" : "fbs_preconference", 
    "1-AIDS 2012-FBS Docs" : "fbs_docs",
    "2-FBS@AIDS 2012-on site docs" : "fbs_on_site_docs",
    "3-AIDS 2012-post DC" : "post_dc",
    "AIDS 2012-Educational Videos" : "educational_videos",
    # Dossier 0-FBS-IAS-AIDS 2012 preconference
    "1-AIDS 20012-Plenary session development" : "plenary_session_development",
    "2-IAS 2013-CCC2 meeting Paris Feb.2012" : "ccc2_meeting_paris_feb_2012",
    "3-AIDS 2012" : "aids_2012",
    "4-IAS-HIV Cure pre-AIDS 2012" : "hiv_cure_pre_aids_2012",
    # Dossier 1-AIDS 20012-Plenary session development
    "IAS-AIDS 2012-Sessions development" : "sessions_development",
    # Dossier 2-IAS 2013-CCC2 meeting Paris Feb.2012
    "IAS-CCC2 meeting IAS 2013-Paris feb. 7, 2012" : "ccc2_meeting_ias_2013_paris_feb_7_2012",
    # Dossier 3-AIDS 2012
    "IAS-AIDS 2012-Proposal for French Ministers" : "proposal_french_ministers",
    "IAS-AIDS 2012-Sessions development" : "sessions_development",
    "IAS-HIV Cure-MC.Penicaud-AB @AIDS2012 Docs" : "hiv_cure-penicaud_ab_docs",
    # Dossier 4-IAS-HIV Cure pre-AIDS 2012
    "IADS-FBS Media London june 2012" : "media_london_june",
    "IAS-HIV Cure-NRI review-S.Deeks revised version 22.06.12" : "nri_review_deeks_revised_22-06-12",
    # Dossier 1-AIDS 2012-FBS Docs
    "1-FBS-Infos@AIDS 2012" : "infos",
    "2-FBS-HIV Cure@AIDS 2012" : "hiv_cure",
    "3-FBS-Invitations @AIDS 2012" : "invitations", 
    "4-FBS@AIDS 2012-Talks & Chairing" : "talk_chairing", 
    # Dossier 2-FBS-HIV Cure@AIDS 2012
    "FBS-Slides Sympo HIV Cure-Pre-AIDS 2012" : "slides_sympo_cure_pre_aids", 
    "IAS-HIV Cure-MC.Penicaud-AB @AIDS2012 Docs" : "penicaud_docs", 
    "IAS-HIV Cure-Nat. Comments & NRI final proofs" : "nat_comments_nri_final_proofs", 
    "IAS-HIV Cure-WG Ethics Meeting @AIDS 2012" : "wg_ethics_meeting", 
    # Dossier 3-FBS-Invitations @AIDS 2012
    "AIDS 2012-IAS ILF Sessions" : "ilf_sessions", 
    "AIDS 2012-WHO Invitation FBS" : "who_invitation_fbs", 
    "ANRS" : "anrs", 
    "Mairie Paris-Pacte Egalité des femmes" : "mairie_paris_pacte_egalite_femmes", 
    # Dossier 4-FBS@AIDS 2012-Talks & Chairing
    "FBS-IAS AIDS 2012-CNIHR meeting" : "cnihr-meeting", 
    "Mairie Paris-Pacte Egalité des femmes" : "mairie_paris_pacte_egalite_femmes", 
    # Dossier 2-FBS@AIDS 2012-on site docs
    "2-FBS-Slides & Talks@DC 2012" : "slides_talks", 
    "AIDS 2012-Closing Speeches" : "closing_speeches", 
    "ANRS-NIDA Meeting Nora Volkow-JFD @ AIDS 2012" : "anrs_nida_meeting_volkow", 
    "IAS-HIV Cure-Advisory Board@AIDS2012-final docs" : "advisory_board_final_docs", 
    "IAS-HIV Cure-WG Ethics @AIDS 2012" : "wg_ethics", 
    # Dossier 2-FBS-Slides & Talks@DC 2012
    "0-Drafts & photos" : "draft_photos", 
    # Dossier AIDS 2012-Closing Speeches
    "WHO@ AIDS 2012 Docs" : "who_docs", 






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