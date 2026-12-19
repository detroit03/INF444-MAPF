# 6. Évaluation expérimentale

Rédaction : Çağlar Fidan. Cette partie décrit le protocole ; les résultats et leur
analyse (section 6.2) seront ajoutés à la fin de l'expérience complète.

## 6.1 Protocole expérimental

**Instances.** Les instances sont générées aléatoirement à partir de graines fixées, sur des
grilles de 8×8, 16×16 et 32×32 cases contenant 10, 20 ou 30 % d'obstacles. Le nombre
d'obstacles correspond exactement à la proportion demandée, arrondie à l'entier le plus
proche. Les départs et les buts sont
tirés parmi des cases distinctes de la plus grande région connexe de la grille, de sorte
que chaque agent puisse atteindre son but lorsqu'il est seul. Pour chaque combinaison de
taille, de densité et de nombre d'agents, dix instances sont générées (graines 0 à 9), et
les quatre méthodes sont évaluées sur exactement les mêmes instances.

**Nombre d'agents.** Le nombre d'agents prend successivement les valeurs 2, 3, 4, 5, 6, 8,
10, 12, 14, 16, 18, 20, 25 et 30. Pour une méthode, une taille et une densité données,
il augmente jusqu'à ce que la méthode échoue sur les dix instances ; les valeurs
supérieures ne sont alors pas testées et sont comptées comme des échecs. Les valeurs pour
lesquelles la grille ne contient pas assez de cases libres sont exclues pour toutes les
méthodes.

**Exécution.** Chaque exécution dispose d'une limite de 60 secondes et se déroule dans un
processus séparé, ce qui isole la mesure de la mémoire. Les expériences ont été menées
sur un ordinateur Apple M1 Pro avec 16 Go de mémoire, sous Python 3.14, avec six
exécutions en parallèle ; ce nombre est réduit à deux pour A* joint, dont la mémoire
peut atteindre plusieurs gigaoctets.

**Mesures.** Chaque solution est contrôlée par un validateur indépendant des algorithmes,
qui vérifie les positions de départ et d'arrivée, la validité de chaque déplacement et
l'absence de conflits de sommet et d'arête. Le taux de réussite est la proportion
d'instances résolues par une solution valide dans la limite de temps. La qualité d'une
solution est mesurée par l'écart relatif de sa somme des coûts à celle de CBS, optimale,
sur la même instance. Lorsque CBS n'a pas résolu l'instance, la référence est la somme
des plus courts chemins individuels, qui est une borne inférieure de l'optimum : l'écart
est alors surestimé. Nous relevons également le nombre de nœuds développés, le temps de
calcul et le pic de mémoire. Pour A* joint, nous calculons le facteur de branchement
effectif b\*, défini par N + 1 = 1 + b\* + (b\*)² + … + (b\*)^d, où N est le nombre de
nœuds générés et d la profondeur de la solution, c'est-à-dire l'instant d'arrivée du
dernier agent.

**Limites du protocole.** Le temps de calcul et le nombre de nœuds sont des médianes sur
les exécutions qui ont abouti. Pour une méthode qui échoue souvent, cette médiane ne
porte que sur les instances les plus faciles et sous-estime donc son coût réel ; c'est
pourquoi elle est toujours lue avec le taux de réussite. Enfin, la mémoire est mesurée
comme l'augmentation du pic de mémoire du processus : pour les très petites recherches,
cette augmentation est nulle.

**Reproductibilité.** L'expérience est relancée par la commande
`python -m experiments.run --config full`, et les figures par
`python -m experiments.plots results/raw/full.csv`. Les paramètres, la version du code
(commit `403e9d2`) et la machine sont enregistrés avec les résultats.
