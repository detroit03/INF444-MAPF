# 5. Visualisation interactive

Rédaction : Önder Akyüz.

Pour voir ce que font les algorithmes et pas seulement leur résultat, nous avons fait une
interface avec Pygame (`python -m viz`). L'utilisateur peut dessiner une carte dans l'éditeur
(obstacles, départs et buts), ouvrir une instance ou en générer une aléatoirement avec les
mêmes paramètres que les expériences. Il choisit ensuite une des huit méthodes (touches 1 à 8)
et la solution est rejouée pas à pas : lecture, pause, pas en avant ou en arrière, vitesse
réglable. Chaque agent a sa couleur (palette Okabe-Ito, lisible pour les daltoniens) et son
but est un drapeau de la même couleur. Les conflits de sommet et d'arête sont encadrés en
rouge au moment où ils se produisent, ce qui montre directement pourquoi A\* indépendant ne
suffit pas. Un panneau affiche le SOC, le makespan, le nombre de nœuds développés, le temps,
le nombre de conflits et si la limite de temps a été atteinte.

La touche T passe en mode recherche. L'interface rejoue alors la trace enregistrée par
l'algorithme, événement par événement, en avant comme en arrière. Pour A\* espace-temps,
chaque case développée est coloriée dans la couleur de l'agent et les valeurs g, h et f du
dernier nœud sont affichées. Pour A\* joint, un état contient la position de tous les agents,
donc toutes les cases sont coloriées ensemble et on voit la recherche s'étaler quand k
augmente. Pour CBS et ses variantes, les contraintes ajoutées et les nœuds de l'arbre de
contraintes sont listés, et une contrainte d'arête encadre les deux cases concernées. La
touche V affiche en plus l'arbre de contraintes à côté de la grille. Il se construit au fil de
la trace : chaque arête a la couleur de l'agent contraint, le nœud courant est entouré en bleu
et le nœud solution est vert. On suit ainsi en même temps les deux niveaux de CBS, les cases
développées par A\* en bas niveau et les nœuds développés par coût croissant en haut niveau.

La touche C lance toutes les méthodes sur la même instance et les compare dans un tableau, le
meilleur SOC étant affiché en vert. Les calculs tournent dans un thread séparé pour que la
fenêtre ne se bloque pas, par exemple pendant A\* joint. Les temps de ce tableau sont
seulement indicatifs, les mesures de la section 6 viennent de `experiments.run`.

Quatre instances préparées s'ouvrent avec F1 à F4 :

- `demo_1` : quatre agents se croisent dans un carrefour. A\* indépendant donne des conflits
  au centre à t = 3, les méthodes coordonnées trouvent un SOC de 29.
- `demo_2` : un couloir avec une seule case latérale. La planification par priorités ne trouve
  pas de solution car l'agent 0, planifié en premier, bloque le couloir. A\* joint et CBS font
  attendre un agent dans la case latérale et obtiennent un SOC de 15.
- `demo_3` : une carte aléatoire 8×8 avec 20 % d'obstacles et 5 agents. Les priorités donnent
  un SOC de 39, CBS trouve l'optimum 35 en moins d'une milliseconde et A\* joint obtient le même
  résultat en environ 2 secondes.
- `demo_4` : un petit entrepôt 7×13 avec 8 agents. Les priorités donnent 79, avec redémarrages
  73, CBS glouton 69, alors que LNS, CBS et CBS avec heuristique exacte trouvent l'optimum 66.
  A\* joint atteint la limite de temps. Le tableau comparatif résume en un écran le compromis
  entre qualité et temps de calcul étudié dans la section 6.
