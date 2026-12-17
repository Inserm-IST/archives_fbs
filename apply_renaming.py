#!/usr/bin/env python3
"""Copie une arborescence en appliquant la table de correspondance des chemins.

La source n'est JAMAIS modifiée : le script crée une COPIE renommée. Il ne fait rien
d'irréversible, n'écrase aucun fichier existant et fonctionne en simulation tant que
--execute n'est pas donné.

Sens aller (par défaut) : <fonds_FBS>  ->  <dest>/<nouveau nom racine>/...
    python apply_renaming.py --src ~/Desktop/fonds_FBS --dest ~/Desktop/fbs_renomme
    python apply_renaming.py --src ~/Desktop/fonds_FBS --dest ~/Desktop/fbs_renomme --execute

Sens retour (retrouver les noms d'origine) :
    python apply_renaming.py --reverse --src ~/Desktop/fbs_renomme/fds_fbs \\
           --dest ~/Desktop/fbs_restaure --execute

--src : le dossier racine lui-même (fonds_FBS, ou fds_fbs pour le sens retour).
Windows : les chemins de plus de 260 caractères sont gérés (préfixe \\\\?\\). Garder une
destination courte (ex. C:\\fbs) et ajouter --abs-limit 259.
"""
import argparse
import csv
import datetime
import hashlib
import os
import shutil
import sys
import unicodedata

IGNORED = {'.DS_Store', 'Thumbs.db', 'desktop.ini'}
CHUNK = 1024 * 1024


def nfc(s):
    return unicodedata.normalize('NFC', s)


def lp(path):
    """Windows : préfixe \\\\?\\ pour dépasser la limite de 260 caractères (sans droits admin).
    Sans effet sur Mac/Linux."""
    if os.name != 'nt':
        return path
    path = os.path.abspath(path)
    if path.startswith('\\\\?\\'):
        return path
    if path.startswith('\\\\'):
        return '\\\\?\\UNC\\' + path[2:]
    return '\\\\?\\' + path


def ck(s):
    """Clé de comparaison : accents normalisés (NFC) et casse ignorée."""
    return nfc(s).casefold()


def ignored(name):
    return name in IGNORED or name.startswith('._')     # ._xxx : fichiers AppleDouble


def load_mapping(path, reverse):
    key_col, val_col = ('new path', 'original path') if reverse else ('original path', 'new path')
    mapping, display = {}, {}
    with open(path, encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            mapping[ck(row[key_col])] = row[val_col]
            display[ck(row[key_col])] = nfc(row[key_col])
    return mapping, display


def scan(src, root_name=None):
    """Parcourt le disque. Retourne ({clé: (chemin réel, est_dossier)}, ambigus, liens).
    root_name : nom que doit porter la racine dans la table (par défaut : nom du dossier)."""
    root_key = './' + ck(root_name or os.path.basename(os.path.normpath(src))).strip()
    root_lp = lp(src)
    entries, ambiguous, links = {root_key: (root_lp, True)}, {}, []
    for cur, dirs, files in os.walk(root_lp, followlinks=False):
        rel = cur[len(root_lp):].strip(os.sep)
        base = root_key if not rel else root_key + '/' + '/'.join(
            ck(s).strip() for s in rel.split(os.sep))
        keep = []
        for name, is_dir in [(d, True) for d in dirs] + [(f, False) for f in files]:
            full = os.path.join(cur, name)
            if os.path.islink(full):
                links.append(full)
                continue
            key = base + '/' + ck(name).strip()
            if key in entries or key in ambiguous:
                ambiguous.setdefault(key, [entries[key][0]] if key in entries else [])
                ambiguous[key].append(full)
                entries.pop(key, None)
                continue
            entries[key] = (full, is_dir)
            if is_dir:
                keep.append(name)
        dirs[:] = keep
    return entries, ambiguous, links


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(CHUNK), b''):
            h.update(block)
    return h.hexdigest()


def nearest_existing(path):
    path = os.path.abspath(path)
    while not os.path.exists(path):
        path = os.path.dirname(path)
    return path


def write_csv(path, header, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__)
    ap.add_argument('--src', required=True, help="dossier racine à copier")
    ap.add_argument('--dest', required=True, help="dossier de destination (créé si besoin)")
    ap.add_argument('--mapping', default='mapping_chemins_final.csv')
    ap.add_argument('--root-name', default=None,
                    help="nom de la racine dans la table (fonds_FBS, ou fds_fbs en sens retour) "
                         "si le dossier --src porte un autre nom")
    ap.add_argument('--reverse', action='store_true', help="retrouver les noms d'origine")
    ap.add_argument('--execute', action='store_true', help="copier réellement (sinon simulation)")
    ap.add_argument('--checksum', action='store_true', help="vérifier chaque fichier par SHA-256 (plus lent)")
    ap.add_argument('--resume', action='store_true', help="reprendre une copie interrompue")
    ap.add_argument('--allow-partial', action='store_true',
                    help="continuer même si le disque et la table ne correspondent pas exactement")
    ap.add_argument('--abs-limit', type=int, default=0,
                    help="longueur maximale du chemin ABSOLU de destination (0 = pas de contrôle ; "
                         "Windows : 259 pour que l'Explorateur et Office ouvrent tout)")
    ap.add_argument('--report-dir', default=None)
    args = ap.parse_args()

    src, dest = os.path.abspath(args.src), os.path.abspath(args.dest)
    if not os.path.isdir(src):
        sys.exit(f"Dossier source introuvable : {src}")
    if dest == src or dest.startswith(src + os.sep) or src.startswith(dest + os.sep):
        sys.exit("La destination ne doit être ni dans la source, ni la contenir.")

    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    report = args.report_dir or f"rapport_renommage_{stamp}"
    os.makedirs(report, exist_ok=True)

    print("Lecture de la table et analyse du disque...")
    mapping, display = load_mapping(args.mapping, args.reverse)
    entries, ambiguous, links = scan(src, args.root_name)

    matched = {k: v for k, v in entries.items() if k in mapping}
    # Fichiers système (.DS_Store, ._xxx, Thumbs.db...) : ignorés seulement s'ils ne sont PAS
    # dans la table (la table en contient : ils sont alors copiés comme les autres)
    not_in_table = sorted(k for k in entries if k not in mapping)
    skipped = [k for k in not_in_table if ignored(os.path.basename(entries[k][0]))]
    unmapped = [k for k in not_in_table if k not in set(skipped)]
    missing = sorted(k for k in mapping if k not in entries and k not in ambiguous)
    n_files = sum(1 for _, (_, d) in matched.items() if not d)
    n_dirs = len(matched) - n_files
    total = sum(os.path.getsize(p) for p, d in matched.values() if not d)
    plain = {k: os.path.join(dest, *mapping[k][2:].split('/')) for k in matched}
    targets = {k: lp(t) for k, t in plain.items()}
    longest = max((len(t) for t in plain.values()), default=0)
    too_long = sorted(k for k, t in plain.items() if args.abs_limit and len(t) > args.abs_limit)
    free = shutil.disk_usage(nearest_existing(dest)).free

    write_csv(os.path.join(report, 'non_mappes.csv'), ['chemin sur le disque absent de la table'],
              [[entries[k][0]] for k in unmapped])
    write_csv(os.path.join(report, 'manquants.csv'), ['chemin de la table absent du disque'],
              [[display[k]] for k in missing])
    write_csv(os.path.join(report, 'ambigus.csv'), ['clé', 'chemins réels (même nom après nettoyage)'],
              [[k, ' | '.join(v)] for k, v in ambiguous.items()])
    write_csv(os.path.join(report, 'ignores.csv'), ['fichier ou lien ignoré'],
              [[entries[p][0] if p in entries else p] for p in skipped + links])
    problems = bool(unmapped or missing or ambiguous)

    summary = [
        f"Source : {src}", f"Destination : {dest}",
        f"Sens : {'retour (noms d' + chr(39) + 'origine)' if args.reverse else 'aller (nouveaux noms)'}",
        f"Éléments appariés : {len(matched)} ({n_dirs} dossiers, {n_files} fichiers, "
        f"{total / 1e9:.2f} Go)",
        f"Sur le disque mais absents de la table : {len(unmapped)}",
        f"Dans la table mais absents du disque : {len(missing)}",
        f"Noms ambigus (deux éléments pour la même clé) : {len(ambiguous)}",
        f"Fichiers système hors table / liens symboliques ignorés : {len(skipped)} / {len(links)}",
        f"Chemin absolu de destination le plus long : {longest} caractères"
        + (f" (limite {args.abs_limit} : {len(too_long)} dépassements)" if args.abs_limit else ""),
        f"Espace libre : {free / 1e9:.2f} Go",
    ]
    print('\n' + '\n'.join(summary) + f"\nRapports : {report}/")
    with open(os.path.join(report, 'resume.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(summary) + '\n')

    if not matched or len(matched) == 1:
        expected_root = display[min(mapping, key=lambda k: k.count('/'))][2:]            # ex. fonds_FBS
        top = {display[k].split('/')[2] for k in mapping if k.count('/') == 2}           # ex. SIP1, SIP2, SIP3
        children = {nfc(n) for n in os.listdir(lp(src))}
        print(f"\nAUCUN ÉLÉMENT APPARIÉ : la table attend une racine nommée « {expected_root} ».")
        children_ck, top_ck = {ck(c) for c in children}, {ck(t) for t in top}
        if children_ck & top_ck:
            print(f"  Le dossier --src contient directement {sorted(children & top) or sorted(top)} : c'est la racine,\n"
                  f"  mais il ne s'appelle pas « {expected_root} ». Ajouter : --root-name {expected_root}")
        elif ck(expected_root) in children_ck:
            print(f"  Le dossier --src contient un sous-dossier « {expected_root} » : le prendre comme source :\n"
                  f"  --src \"{os.path.join(src, expected_root)}\"")
        else:
            print(f"  Contenu de --src : {sorted(children)[:10]} ... Pointer --src vers le dossier\n"
                  f"  qui contient {sorted(top)}.")


    if not args.execute:
        print("\nSIMULATION : rien n'a été copié. Relancer avec --execute pour copier.")
        for k in list(matched)[:5]:
            print(f"  {k}\n    -> {mapping[k]}")
        return
    if problems and not args.allow_partial:
        sys.exit("\nARRÊT : le disque et la table ne correspondent pas (voir les rapports). "
                 "Corriger, ou relancer avec --allow-partial.")
    if too_long:
        sys.exit(f"\nARRÊT : {len(too_long)} chemins de destination dépassent --abs-limit.")
    if free < total * 1.05:
        sys.exit("\nARRÊT : espace disque insuffisant.")
    if os.path.exists(dest) and os.listdir(dest) and not args.resume:
        sys.exit("\nARRÊT : la destination n'est pas vide (utiliser --resume pour reprendre).")

    # ------------------------------------------------------------ copie
    journal_path = os.path.join(report, 'journal_copie.csv')
    errors = copied = skipped_ok = 0
    ordered = sorted(matched, key=lambda k: (k.count('/'), k))
    with open(journal_path, 'w', encoding='utf-8', newline='') as jf:
        jw = csv.writer(jf)
        jw.writerow(['statut', 'source', 'destination', 'taille', 'sha256'])
        for n, k in enumerate(ordered, 1):
            s, is_dir = matched[k]
            t = targets[k]
            try:
                if is_dir:
                    os.makedirs(t, exist_ok=True)
                    continue
                os.makedirs(os.path.dirname(t), exist_ok=True)
                size = os.path.getsize(s)
                digest = sha256(s) if args.checksum else ''
                if os.path.exists(t):
                    same = os.path.getsize(t) == size and (not args.checksum or sha256(t) == digest)
                    if args.resume and same:
                        skipped_ok += 1
                        jw.writerow(['deja_copie', s, t, size, digest])
                        continue
                    raise FileExistsError("la destination existe déjà et diffère")
                shutil.copy2(s, t)
                if os.path.getsize(t) != size or (args.checksum and sha256(t) != digest):
                    raise OSError("la copie ne correspond pas à la source")
                copied += 1
                jw.writerow(['copie', s, t, size, digest])
            except Exception as e:                       # on continue et on journalise
                errors += 1
                jw.writerow([f'ERREUR: {e}', s, t, '', ''])
            if n % 2000 == 0:
                print(f"  {n}/{len(ordered)} éléments traités...")
    for k in reversed(ordered):                          # dates des dossiers, du plus profond au plus haut
        s, is_dir = matched[k]
        if is_dir and os.path.isdir(targets[k]):
            shutil.copystat(s, targets[k])

    # ------------------------------------------------------------ vérification finale
    bad = [k for k in matched
           if not os.path.exists(targets[k])
           or (not matched[k][1] and os.path.getsize(targets[k]) != os.path.getsize(matched[k][0]))]
    print(f"\nCopie terminée : {copied} fichiers copiés, {skipped_ok} déjà présents, {errors} erreurs.")
    print(f"Vérification : {len(matched) - len(bad)}/{len(matched)} éléments présents à destination "
          f"avec la bonne taille. Journal : {journal_path}")
    if errors or bad:
        sys.exit(1)


if __name__ == '__main__':
    main()
