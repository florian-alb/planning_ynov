# Planning : décisions du brainstorming

> **Mise à jour :** ce brainstorming précède les modèles de la base, qui font foi désormais (voir [planning-api.md](planning-api.md)). Ce qui a changé depuis :
> - hiérarchie **1 organisation → 0..n équipes → 0..n projets** ; une équipe sans projet est son propre projet ;
> - le **super-admin** crée les organisations et y invite les admins ; l'**admin** crée les équipes de son organisation et y ajoute les collaborateurs (rôle stocké dans `employees.role`) ;
> - les types de statut sont devenus des **événements** communs à toutes les organisations (code, couleur, compte comme travaillé / télétravail, décompté des quotas, à valider, actif), sans caractéristique `onsite` ni `oncall` ;
> - une saisie porte sur **une demi-journée** (matin / après-midi) : pas de journée entière, pas d'astreinte pour l'instant.

Application web interne de gestion et de visualisation des plannings d'équipes : qui travaille, où et quand.

## Rôles

- **Super-admin** : invite les admins.
- **Admin** : gère **une ou plusieurs équipes** (il est toujours membre d'une équipe, où il pose ses propres saisies). Crée ses équipes et leurs projets, gère les collaborateurs, les types de statut et les règles, saisit et corrige pour les autres, valide les saisies.
- **Utilisateur** : interne ou prestataire. Appartient à **1 seule équipe**, et à 0 ou plusieurs projets de cette équipe.

## Équipes et projets

- Une équipe peut être découpée en projets (ex : backend, frontend). Certains membres n'ont aucun projet.
- On ne voit que le planning de son équipe, filtrable par projet ou par collaborateur.

## Saisies

- Déclaratives, possibles dans le passé.
- Aucune saisie = présent sur site.
- Par demi-journée : au plus 1 statut principal (onsite, offsite ou absence) et 1 info (texte libre, cumulable).
- Poser 1 jour = poser 2 demi-journées.
- Astreinte : toujours sur une journée entière, possible le week-end ou un jour férié, refusée seulement si la journée est entièrement non travaillée.
- Certains types sont à valider (paramétrable) : la saisie apparaît « non validée » jusqu'à ce qu'un admin la valide. Une demande refusée est supprimée.
- Une saisie invalide est rejetée par l'API (erreur 4xx) et n'est jamais enregistrée.

## Types de statut

Un type de statut combine 4 caractéristiques :

| Caractéristique | Sens |
| --- | --- |
| `worked` | la personne travaille |
| `onsite` | elle est sur site |
| `oncall` | c'est une astreinte |
| `decount-on-quota` | la saisie compte dans les quotas |

Chaque équipe a ses propres types : l'admin les crée à partir de ces caractéristiques, par exemple :

| Type | worked | onsite | oncall | decount-on-quota |
| --- | --- | --- | --- | --- |
| Télétravail | oui | non | non | oui |
| TTX (télétravail exceptionnel) | oui | non | non | non |
| Congé | non | non | non | oui |
| Astreinte | oui | non | oui | oui |

Il règle aussi si le type est à valider, et s'il est actif.

L'info (« enfant malade ») est un texte libre facultatif sur la saisie, pas un type.

## Calendrier

- Week-ends et jours fériés français, calculés.
- Aucun statut principal ces jours-là, seulement l'astreinte.

## Règles et compteurs

- Créées par un admin, activables, dans le cadre de son équipe : visent l'équipe, un de ses projets ou un type de collaborateur.
- Exemples : télétravail par mois ou par an, jours travaillés des prestataires, astreintes maximum.
- Dépassement jamais bloquant : marqueur dans le frontend.
- Compteur = consommé, comparé à la limite de la règle. Les saisies non validées comptent.

## Planning et statistiques

- Le planning n'est pas stocké : il est calculé par an à partir des saisies et du calendrier.
- Statistiques (présence sur site, télétravail, astreintes) : les siennes pour un utilisateur, celles des équipes qu'il gère pour un admin.
