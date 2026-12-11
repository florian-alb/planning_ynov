# Planning : récap des étapes 1 et 2

> **Archive :** première version des étapes 1 et 2, remplacée par [planning-api.md](planning-api.md), dérivé des modèles de la base.

Planning est une API appelée par une application web. Elle permet à un manager de prévoir l'effectif de son équipe en demi-journées et de suivre les quotas d'événements (congés, télétravail, formations…).

Deux rôles dans une équipe : **manager** et **membre**.

---

## Étape 1 : inventaire des ressources

| Ressource | Nature | Description | Données principales | Relations | Qui y accède |
| --- | --- | --- | --- | --- | --- |
| Équipe | Chose | Groupe de personnes partageant un planning | nom | A un ou plusieurs managers ; a des appartenances, des événements et des quotas | Tous : consulter. Manager : modifier |
| Utilisateur | Chose | Personne qui utilise l'application | nom, prénom, e-mail, type (interne / externe) | Peut appartenir à plusieurs équipes (via Appartenance) | Lui-même : consulter et modifier son profil. Collègues et managers : consulter |
| Appartenance | Chose | Lien entre un utilisateur et une équipe | rôle (manager ou membre), date d'entrée | Appartient à une équipe ; désigne un utilisateur | Membres de l'équipe : consulter. Manager : ajouter un membre, changer son rôle, le retirer |
| Événement | Chose | Absence ou activité saisie sur une demi-journée, enregistrée sans validation | date, demi-journée (matin / après-midi) | Appartient à un membre d'une équipe ; a un type d'événement | Membres : voir ceux de toute l'équipe ; créer, modifier, supprimer les leurs. Manager : modifier tous ceux de l'équipe |
| Type d'événement | Chose | Catégorie paramétrable (congé, télétravail, formation…) | libellé | Utilisé par des événements et des quotas | Tous : consulter. Manager : créer, modifier, supprimer |
| Quota | Chose | Règle qui fixe une limite sans bloquer la saisie | limite, période, portée (globale, équipe, type d'employé) | Porte sur un type d'événement ; global ou propre à une équipe ; peut viser un type d'employé (ex : externes) | Manager : créer, modifier, supprimer. Membres : consulter |
| Suivi des quotas | Vue calculée | Consommation comparée aux quotas, avec les dépassements | période, consommé, limite, dépassement | Calculé à partir des événements et des quotas d'une équipe | Manager et membres : consulter (lecture seule) |

**Règles métier**

- Un membre saisit ses événements par demi-journée, même si le quota est dépassé : le quota alerte, il ne bloque pas.
- Le manager ajoute ou retire les membres, modifie les événements de l'équipe et paramètre les quotas.

---

## Étape 2 : arbre des URI

```mermaid
flowchart LR
    teams["/teams"] --> teamId["/{id}"]
    teamId --> teamMemberships["/memberships"]
    teamId --> teamEvents["/events"]
    teamId --> teamQuotas["/quotas"]
    teamId --> quotaUsage["/quota-usage"]

    users["/users"] --> me["/me"]
    me --> myMemberships["/memberships"]

    memberships["/memberships"] --> membershipId["/{id}"]
    events["/events"] --> eventId["/{id}"]
    eventTypes["/event-types"] --> eventTypeId["/{id}"]
    quotas["/quotas"] --> quotaId["/{id}"]
```

Collection → élément → sous-ressource. 2 niveaux au plus.

**Correspondance ressource → URI**

| Ressource | URI |
| --- | --- |
| Équipe | `/teams` |
| Utilisateur | `/users` |
| Appartenance | `/memberships` |
| Événement | `/events` |
| Type d'événement | `/event-types` |
| Quota | `/quotas` |
| Suivi des quotas | `/teams/{id}/quota-usage` |

**Paramètres de requête**

| URI | Paramètres |
| --- | --- |
| `/teams/{id}/memberships` | `?role=` |
| `/teams/{id}/events` | `?from=` `&to=` `&membershipId=` `&typeId=` |
| `/teams/{id}/quota-usage` | `?from=` `&to=` |

**Choix justifiés**

- Sous une équipe, on liste et on crée. Un élément existant se lit, se modifie ou se supprime à sa racine (`/events/{id}`), pour ne pas dépasser 2 niveaux.
- Le manager ajoute un membre en créant une appartenance : `/teams/{id}/memberships`.
- `/quotas` contient les règles globales, `/teams/{id}/quotas` celles d'une équipe. Les deux se modifient par `/quotas/{id}`.
- `/users/me` désigne la personne connectée.
- `quota-usage` est au singulier : il n'y en a qu'un par équipe.
- Le planning, c'est la liste des événements d'une équipe filtrée par période.
