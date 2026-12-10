Plannig 

Planning est une application de gestion d'équipe qui permet aux manager de prévoir l'effectif de leur équipe en demi-journée. Le but de l'application est de faciliter la planification des ressources humaines et faciliter la vue des quotas d'evenements comme les congés, le teletravail, les formations, etc.

Api appelée par une application web. 

3 acions principales :
- Ajouter un membre à l'équipe
- Un membre renseigne un événement (congé, télétravail, formation, etc.)
- Un manager peut visualiser les événements de son équipe et les quotas d'événements.

Données principales :
- Membre : nom, prénom, type (interne/externe), rôle (manager ou membre)
- Événement : type (congé, télétravail, formation, etc.), date. Forcement en demi-journée
- Type d'événement : congé, télétravail, formation, etc.

Regle metier de base :
- Les membres sont libre d'ajouter des evenenements pour eux memes en demi-journée meme si le quota est dépassé. Le manager peut visualiser les evenements de son équipe et les quotas d'evenements.
- Le manager peut donner l'accès au planning aux membres, modifier les evenements et les quotas d'evenements. Il peut aussi supprimer un membre de l'équipe.