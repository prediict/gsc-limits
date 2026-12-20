<p align="center">
<img src="https://github.com/prediict.png" width="72" alt="Prediict">
</p>

<h1 align="center">gsc-limits</h1>

<p align="center">
Toutes les limites documentées des données Google Search Console, chacune avec sa source, et un outil qui mesure la part cachée de votre propre export.
</p>

<p align="center">
<a href="https://prediict.github.io/gsc-limits/"><b>Essayer dans le navigateur</b></a> ·
<a href="https://huggingface.co/spaces/BlackcatSEO/gsc-coverage">Hugging Face</a> ·
<a href="LIMITS.md">Toutes les limites</a> ·
<a href="README.md">English</a>
</p>

---

Le tableau des requêtes de Search Console n'atteint jamais le total de clics du graphique au-dessus. Deux causes. Les requêtes tapées par trop peu de personnes sont anonymisées et n'ont de ligne nulle part. Et l'interface ne liste que 1 000 lignes au maximum : sur un site à longue traîne, le reste est coupé. On le sait en théorie ; on sait rarement si l'écart sur son propre site est de 5 % ou de 50 %.

`gsc-coverage` lit l'export que vous avez déjà et vous le dit.

```bash
pip install git+https://github.com/prediict/gsc-limits
gsc-coverage ~/Téléchargements/export-performances.zip
```

La version navigateur, sur [prediict.github.io/gsc-limits](https://prediict.github.io/gsc-limits/), fait tourner le même code (un test vérifie que Python et JavaScript donnent le même rapport) et n'envoie le fichier nulle part.

## Comment ça marche

1. Dans Search Console : Performances, Résultats de recherche, choisissez la période, puis Exporter, Télécharger au format CSV. Vous obtenez un zip avec un CSV par onglet.
2. L'outil reconnaît chaque fichier à son contenu (dates, URL, appareils) et à son en-tête, en plusieurs langues : un export en français ou en allemand fonctionne. Les nombres avec virgule, espace ou `%` sont lus dans les deux conventions.
3. Le tableau Dates donne les totaux du graphique, qui incluent les requêtes anonymisées. Le tableau Requêtes donne ce qui est listé. La différence, c'est ce que vous ne voyez pas.
4. Si le tableau Requêtes compte moins de 1 000 lignes, toute la différence vient des requêtes anonymisées. S'il en compte exactement 1 000, la différence inclut aussi la longue traîne au-delà de la ligne 1 000, que l'[API Search Console](https://developers.google.com/webmaster-tools/v1/how-tos/all-your-data) récupère jusqu'à 50 000 lignes par jour.
5. Pays et appareils sont comparés au total du graphique. Google exporte toutes les données des tableaux sans dimension requête ou page : un gros écart signale des fichiers issus de périodes ou de filtres différents.

## Les limites

[LIMITS.md](LIMITS.md) liste chaque limite avec la page Google qui l'énonce, vérifiée le 19 décembre 2026 (en anglais).

| Limite | Valeur |
|---|---|
| Lignes dans l'interface et son export | 1 000 |
| Lignes par requête via l'API | 25 000 |
| Lignes par jour, par propriété et par type de recherche via l'API | 50 000 |
| Historique conservé | 16 mois |
| Requêtes anonymisées | Aucune ligne dans le tableau, l'export ou l'API ; lignes signalées sans texte dans l'export BigQuery |

## Limites de l'outil

Il mesure l'écart, il ne le comble pas. Quand l'export est plafonné à 1 000 lignes, il ne sépare pas les requêtes anonymisées de la longue traîne, et il n'appelle pas l'API. Le format CSV a été testé sur des exports de synthèse en anglais et en français ; si le vôtre n'est pas lu, ouvrez une [issue](https://github.com/prediict/gsc-limits/issues) avec la ligne d'en-tête de chaque fichier (aucune donnée nécessaire).

## Qui l'a fait

[Prediict](https://prediict.ai/) lit les données Search Console d'un site via l'API, mois par mois, plutôt que l'export plafonné. Ce dépôt publie les faits derrière ce choix et un moyen gratuit de les vérifier sur son propre site. L'analyse, elle, reste dans Prediict.

Voir aussi : [seo-md-spec](https://github.com/prediict/seo-md-spec), un format ouvert pour les briefs d'action SEO. Du même auteur chez [BlackCat SEO](https://github.com/blackcat-seo) : [leak-atlas](https://github.com/blackcat-seo/leak-atlas), [seo-humanizer](https://github.com/blackcat-seo/seo-humanizer).

## Licence

Code sous licence MIT. [LIMITS.md](LIMITS.md) sous [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
