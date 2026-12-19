# 6. Complément : mémoire et makespan

(À intégrer dans la section 6.2, chiffres calculés sur full.csv et variants.csv ; une
exécution présente dans les deux fichiers est prise dans full.csv. 1 Mo = 2^20 octets.)

**Mémoire.** Pour la plupart des exécutions, l'augmentation du pic de mémoire est nulle, car
la recherche reste petite. Les différences apparaissent sur les instances difficiles. Les
méthodes qui ne font que des recherches espace-temps (priorités, priorités avec redémarrages,
LNS) ne dépassent jamais 20 Mo. CBS et ses variantes gardent toutes les feuilles de l'arbre
de contraintes avec leurs chemins : une exécution qui atteint la limite de 60 s utilise en
médiane 300 à 700 Mo selon la variante, et jusqu'à 2,2 Go. A\* joint est la méthode la plus
coûteuse : sa médiane passe de 7 Mo à 4 agents à 130 Mo à 5 agents puis environ 2 Go à partir
de 8 agents, avec un maximum de 3,9 Go. C'est cette croissance qui nous a obligés à limiter à
deux le nombre d'exécutions parallèles d'A\* joint.

| Méthode | Max. (solution trouvée) | Médiane (limite atteinte) | Max. (toutes) |
|---|---|---|---|
| Priorités | 4 Mo | - | 9 Mo |
| Priorités avec redémarrages | 17 Mo | - | 17 Mo |
| LNS | 16 Mo | - | 16 Mo |
| CBS glouton | 693 Mo | 305 Mo | 1,5 Go |
| CBS | 595 Mo | 577 Mo | 2,1 Go |
| CBS, heuristique exacte | 1,1 Go | 715 Mo | 2,2 Go |
| A\* joint | 2,2 Go | 1,9 Go | 3,9 Go |

**Makespan.** CBS minimise la somme des coûts, pas le makespan, nous n'avons donc pas de
référence optimale pour le makespan. Sur les instances résolues à la fois par CBS et par une
autre méthode, le makespan est presque toujours identique : il est plus grand que celui de CBS
dans 11 % des cas pour la planification par priorités (écart moyen 1,5 %) et dans 5 % des cas
au plus pour les autres méthodes. Le makespan ne distingue donc pas vraiment les méthodes, la
différence de qualité se voit sur la somme des coûts.
