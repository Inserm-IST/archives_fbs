#!/usr/bin/env python3
"""Construit la table de correspondance « ancien chemin -> nouveau chemin ».

Entrée  : arbo_full_paths_fbs.txt (un chemin par ligne, issu de arborescence_fbs.txt)
Sortie  : mapping_chemins_final.csv, mapping_segments_final.csv, LISEZMOI_renommage.txt

Ce script ne touche à aucun fichier : il ne fait que calculer les nouveaux noms.
Il remplace format_path() du notebook et corrige quatre défauts constatés sur la
table précédente (mapping_chemins_v4.csv) :
  1. un point dans un nom de dossier était pris pour une extension : le dossier
     n'était pas renommé comme dans les chemins de ses enfants (4 821 fichiers
     « orphelins ») et une partie du nom n'était ni nettoyée ni abrégée ;
  2. 40 chemins aboutissaient au même nom (ex. « inf+ » et « inf- ») ;
  3. la dernière ligne du fichier d'arborescence était supprimée ;
  4. les lignes en double du fichier d'arborescence étaient conservées.

Étapes : (v2) nettoyage + dictionnaire, (v3) retrait des séquences déjà présentes chez
les dossiers parents, (v4) plafonnement des noms restants avec identifiant ~NNNN,
puis dédoublonnage par identifiant si deux chemins distincts se rejoignent.
"""
import argparse
import csv
import datetime
import os
import re
import sys
import unicodedata

import unidecode

from shorten_rules import SHORTEN_RULES

SEUIL = 200          # longueur maximale d'un chemin relatif
MIN_RUN = 3          # séquence minimale (en mots) retirée si déjà présente chez un ancêtre
CAPS = [80, 70, 60, 50, 45, 40, 35, 30, 25, 20]   # plafonds testés, du moins au plus agressif
EXT_RE = re.compile(r'\.[A-Za-z0-9]{1,5}')
ID_RE = re.compile(r'~\d+$')
RULES = [(lg, sh, lg.lower()) for lg, sh in SHORTEN_RULES.items()]


# ---------------------------------------------------------------- noms (v2)
def split_ext(name):
    """Sépare une VRAIE extension (1 à 5 caractères alphanumériques) du nom."""
    stem, ext = os.path.splitext(name)
    if stem and EXT_RE.fullmatch(ext):
        return stem, ext
    return name, ''


_cache = {}


def normalize(name):
    """Nettoie UN nom (un seul segment) puis applique le dictionnaire."""
    if name not in _cache:
        s = re.sub(r'[^A-Za-z0-9]+', '_', unidecode.unidecode(name)) or '_'
        for long, short, long_low in RULES:
            s = s.replace(long, short)
            s = s.lower().replace(long_low, short)
        _cache[name] = s
    return _cache[name]


# ---------------------------------------------------------------- v3
def remove_shared_runs(child, ancestors, min_run=MIN_RUN):
    """Retire de `child` toute suite de >= min_run mots déjà présente chez un ancêtre."""
    c = child.split('_')
    anc = [a.split('_') for a in ancestors]
    keep, i = [True] * len(c), 0
    while i < len(c):
        best = 0
        for a in anc:
            for j in range(len(a)):
                k = 0
                while i + k < len(c) and j + k < len(a) and c[i + k] == a[j + k]:
                    k += 1
                best = max(best, k)
        if best >= min_run:
            keep[i:i + best] = [False] * best
            i += best
        else:
            i += 1
    if not any(keep):
        keep[-1] = True
    return '_'.join(t for t, k in zip(c, keep) if k)


# ---------------------------------------------------------------- utilitaires
def join(stems, ext):
    return '/'.join(stems) + ext


def prefixes_of(stems):
    return ['/'.join(stems[:i + 1]) for i in range(len(stems))]


def read_paths(path):
    out = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            p = line.rstrip('\r\n')
            if p and p != '.':                       # '.' = ligne racine, pas un fichier
                out.append('/'.join(unicodedata.normalize('NFC', s) for s in p.split('/')))
    unique = list(dict.fromkeys(out))
    return unique, len(out) - len(unique)


def final_key(path):
    """Clé de comparaison pour un disque insensible à la casse (macOS/Windows)."""
    return unicodedata.normalize('NFC', path).casefold()


# ---------------------------------------------------------------- pipeline
def build(paths, seuil=SEUIL):
    parents = {p.rsplit('/', 1)[0] for p in paths if '/' in p}
    rows = []
    for p in paths:
        segs = p.split('/')
        is_dir = p in parents
        stems, ext = [], ''
        for i, seg in enumerate(segs):
            if i == 0 and seg == '.':
                stems.append('.')
            elif i == len(segs) - 1 and not is_dir:
                stem, ext = split_ext(seg)
                stems.append(normalize(stem))
            else:
                stems.append(normalize(seg))
        rows.append({'orig': p, 'segs': segs, 'ext': ext, 'v2': stems, 'is_dir': is_dir})

    # ---- v3 : retrait des séquences déjà présentes chez les ancêtres
    too_long = [r for r in rows if len(join(r['v2'], r['ext'])) > seuil]
    pre3 = {pre for r in too_long for pre in prefixes_of(r['v2'])}
    memo = {}
    for r in rows:
        v3 = []
        for i, (s, pre) in enumerate(zip(r['v2'], prefixes_of(r['v2']))):
            if pre in pre3:
                if pre not in memo:
                    memo[pre] = remove_shared_runs(s, r['v2'][:i])
                v3.append(memo[pre])
            else:
                v3.append(s)
        r['v3'] = v3

    # ---- v4 : plafonnement avec identifiant unique ~NNNN
    segments = []                                     # table documentaire
    still = [r for r in rows if len(join(r['v3'], r['ext'])) > seuil]
    pre4 = {pre for r in still for pre in prefixes_of(r['v3'])}
    chosen_cap, table = None, {}
    for cap in CAPS:
        targets = sorted(p for p in pre4 if len(p.rsplit('/', 1)[-1]) > cap)
        width = max(4, len(str(len(targets))))
        table = {}
        for n, pre in enumerate(targets, start=1):
            ident = f"~{n:0{width}d}"
            seg = pre.rsplit('/', 1)[-1]
            table[pre] = (ident, seg[:cap - len(ident)].rstrip('_') + ident)
        ok = all(
            len(join([table[pre][1] if pre in table else s
                      for s, pre in zip(r['v3'], prefixes_of(r['v3']))], r['ext'])) <= seuil
            for r in still)
        chosen_cap = cap
        if ok:
            break
    for r in rows:
        r['v4'] = [table[pre][1] if pre in table else s
                   for s, pre in zip(r['v3'], prefixes_of(r['v3']))]
    for pre, (ident, nom) in table.items():
        segments.append({'id': ident, 'motif': 'plafond', 'chemin du segment': pre,
                         'nom avant': pre.rsplit('/', 1)[-1], 'nom après': nom})

    # ---- dédoublonnage : deux chemins distincts ne doivent jamais se rejoindre
    n_id = max([int(ID_RE.search(s['id']).group()[1:]) for s in segments] or [0])
    width = max([len(s['id']) - 1 for s in segments] + [4])
    ids = {}                                          # préfixe d'origine -> identifiant
    for r in rows:
        r['final'] = list(r['v4'])
    for _ in range(10):
        groups = {}
        for r in rows:
            groups.setdefault(final_key(join(r['final'], r['ext'])), []).append(r)
        dup = [g for g in groups.values() if len(g) > 1]
        if not dup:
            break
        for g in dup:
            segs_l = [r['segs'] for r in g]
            depth = next((i for i in range(min(map(len, segs_l)))
                          if len({s[i] for s in segs_l}) > 1), None)
            if depth is None:
                continue
            for pre in sorted({'/'.join(s[:depth + 1]) for s in segs_l}):
                if pre not in ids:
                    n_id += 1
                    ids[pre] = f"~{n_id:0{width}d}"
        for r in rows:
            r['final'] = list(r['v4'])
            for i, pre in enumerate(['/'.join(r['segs'][:k + 1]) for k in range(len(r['segs']))]):
                if pre in ids:
                    base = r['v4'][i]
                    r['final'][i] = base[:max(len(base) - len(ids[pre]), 3)].rstrip('_') + ids[pre]
    for pre, ident in ids.items():
        segments.append({'id': ident, 'motif': 'collision', 'chemin du segment': pre,
                         'nom avant': '', 'nom après': ''})

    for r in rows:
        r['new v2'] = join(r['v2'], r['ext'])
        r['new v3'] = join(r['v3'], r['ext'])
        r['new'] = join(r['final'], r['ext'])
    return rows, segments, chosen_cap, len(ids)


# ---------------------------------------------------------------- contrôles
def verify(rows, seuil=SEUIL):
    errors = []
    news = [r['new'] for r in rows]
    keys = [final_key(p) for p in news]
    n_dup = len(keys) - len(set(keys))
    if n_dup:
        errors.append(f"{n_dup} chemins finaux en double (casse et accents ignorés)")
    too_long = sum(len(p) > seuil for p in news)
    if too_long:
        errors.append(f"{too_long} chemins finaux > {seuil} caractères")
    existing = set(news)
    orphans = [p for p in news if '/' in p and p.rsplit('/', 1)[0] not in existing
               and p.rsplit('/', 1)[0] != '.']
    if orphans:
        errors.append(f"{len(orphans)} chemins dont le dossier parent n'est pas dans la table")
    bad = [p for p in news if not re.fullmatch(r'[A-Za-z0-9_./~]+', p)]
    if bad:
        errors.append(f"{len(bad)} chemins avec des caractères hors [A-Za-z0-9_./~]")
    depth = [r['orig'] for r in rows if r['orig'].count('/') != r['new'].count('/')]
    if depth:
        errors.append(f"{len(depth)} chemins dont la profondeur a changé")
    empty = [p for p in news if any(s == '' or s.endswith(('.', ' ')) for s in p.split('/')[1:])]
    if empty:
        errors.append(f"{len(empty)} chemins avec un nom vide ou finissant par un point/espace")
    return errors


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--input', default='arbo_full_paths_fbs.txt')
    ap.add_argument('--outdir', default='.')
    ap.add_argument('--seuil', type=int, default=SEUIL)
    args = ap.parse_args()

    paths, n_dup_in = read_paths(args.input)
    print(f"{len(paths)} chemins lus ({n_dup_in} lignes en double ignorées)")
    rows, segments, cap, n_coll = build(paths, args.seuil)
    errors = verify(rows, args.seuil)

    os.makedirs(args.outdir, exist_ok=True)
    out_map = os.path.join(args.outdir, 'mapping_chemins_final.csv')
    with open(out_map, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['original path', 'new path v2', 'new path v3', 'new path'])
        for r in rows:
            w.writerow([r['orig'], r['new v2'], r['new v3'], r['new']])
    with open(os.path.join(args.outdir, 'mapping_segments_final.csv'), 'w',
              encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['id', 'motif', 'chemin du segment', 'nom avant', 'nom après'])
        w.writeheader()
        w.writerows(sorted(segments, key=lambda s: s['id']))

    n_changed = sum(r['orig'] != r['new'] for r in rows)
    n_cap = sum(s['motif'] == 'plafond' for s in segments)
    readme = f"""RENOMMAGE DES CHEMINS DU FONDS FBS - {datetime.date.today().isoformat()}

OBJECTIF
Ramener tous les chemins relatifs à {args.seuil} caractères ou moins, sans perdre
l'information : chaque nouveau chemin est relié à son chemin d'origine par
mapping_chemins_final.csv.

ÉTAPES (colonnes de mapping_chemins_final.csv)
- new path v2 : accents et caractères spéciaux remplacés par « _ », minuscules,
  abréviations du dictionnaire (shorten_rules.py). Extension conservée telle quelle.
- new path v3 : retrait des séquences de {MIN_RUN} mots ou plus déjà présentes dans un
  dossier parent.
- new path : plafonnement des noms encore trop longs ({n_cap} noms, plafond de {cap}
  caractères), puis dédoublonnage ({n_coll} noms).

CONVENTION
- Un nom contenant « ~ » a été tronqué ou dédoublonné : <début du nom>~<identifiant>.
  Le « ~ » n'existe dans aucun nom autrement. L'identifiant est unique pour tout le fonds.
- Seule une extension de 1 à 5 caractères alphanumériques est traitée comme extension ;
  un point dans un nom de dossier est un caractère spécial comme un autre.
- La règle est appliquée par dossier : tous les fichiers d'un même dossier se retrouvent
  sous le même nom de dossier.

FICHIERS DE RÉFÉRENCE (à conserver ensemble avec le fonds)
- mapping_chemins_final.csv : une ligne par dossier ou fichier (chemin d'origine ->
  nouveau chemin). C'est la référence pour toute inversion.
- mapping_segments_final.csv : liste des noms tronqués ou dédoublonnés et de leur identifiant.
- shorten_rules.py : dictionnaire d'abréviations utilisé.

POUR INVERSER
python apply_renaming.py --reverse --src <arborescence renommée> --dest <dossier de
restauration> --mapping mapping_chemins_final.csv --execute

LIMITES
Les noms d'origine avec espace en début ou fin de nom ont perdu cet espace dans le fichier
d'arborescence : la restauration les rend sans cet espace. Les identifiants valent pour ce
corpus : si le corpus change, régénérer la table.
"""
    with open(os.path.join(args.outdir, 'LISEZMOI_renommage.txt'), 'w', encoding='utf-8') as f:
        f.write(readme)

    lengths = [len(r['new']) for r in rows]
    print(f"{n_changed} chemins modifiés | plafond retenu : {cap} | {n_cap} noms plafonnés | "
          f"{n_coll} noms dédoublonnés | longueur max : {max(lengths)}")
    if errors:
        print("\nERREURS DE CONTRÔLE :")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("Contrôles : chemins uniques, tous ≤ seuil, arborescence cohérente, "
          "caractères sûrs, profondeur conservée : OK")
    print(f"Écrit dans {args.outdir} : mapping_chemins_final.csv, "
          "mapping_segments_final.csv, LISEZMOI_renommage.txt")


if __name__ == '__main__':
    main()
