# Étape 2 : arbre des URI

```mermaid
flowchart LR
    teams["/teams"] --> teamId["/{id}"]
    teamId --> teamMembers["/members"]
    teamId --> teamAdmins["/admins"]
    teamId --> teamProjects["/projects"]
    teamId --> teamStatusTypes["/status-types"]
    teamId --> teamRules["/rules"]
    teamId --> teamEntries["/entries"]
    teamId --> teamPlanning["/planning"]
    teamId --> teamCounters["/counters"]
    teamId --> teamStatistics["/statistics"]

    users["/users"] --> userId["/{id} ou /me"]
    userId --> userEntries["/entries"]
    userId --> userCounters["/counters"]
    userId --> userStatistics["/statistics"]

    projects["/projects"] --> projectId["/{id}"]
    projectId --> projectParticipants["/participants"]

    entries["/entries"] --> entryId["/{id}"]
    entryId --> validation["/validation"]

    invitations["/invitations"] --> invitationId["/{id}"]
    invitationId --> acceptance["/acceptance"]

    administrations["/administrations"] --> administrationId["/{id}"]
    participations["/participations"] --> participationId["/{id}"]
    statusTypes["/status-types"] --> statusTypeId["/{id}"]
    rules["/rules"] --> ruleId["/{id}"]
    holidays["/public-holidays"]

    classDef collection fill:#ffffff,stroke:#0f7b66,stroke-width:2px,color:#0f7b66
    classDef item fill:#ffffff,stroke:#2f7ed8,stroke-width:2px,color:#2f7ed8
    classDef sub fill:#ffffff,stroke:#c88a00,stroke-width:2px,color:#111a2e

    class teams,users,projects,entries,invitations,administrations,participations,statusTypes,rules,holidays collection
    class teamId,userId,projectId,entryId,invitationId,administrationId,participationId,statusTypeId,ruleId item
    class teamMembers,teamAdmins,teamProjects,teamStatusTypes,teamRules,teamEntries,teamPlanning,teamCounters,teamStatistics,userEntries,userCounters,userStatistics,projectParticipants,validation,acceptance sub
```

Vert : collection. Bleu : un élément. Jaune : ce qui n'existe qu'à travers lui. 2 niveaux au plus.

## Correspondance avec l'inventaire

| Ressource      | Lister / créer                    | Lire / modifier / supprimer |
| -------------- | --------------------------------- | --------------------------- |
| Utilisateur    | `/teams/{id}/members`             | `/users/{id}`, `/users/me`  |
| Invitation     | `/invitations`                    | `/invitations/{id}`         |
| Équipe         | `/teams`                          | `/teams/{id}`               |
| Administration | `/teams/{id}/admins`              | `/administrations/{id}`     |
| Projet         | `/teams/{id}/projects`            | `/projects/{id}`            |
| Participation  | `/projects/{id}/participants`     | `/participations/{id}`      |
| Type de statut | `/teams/{id}/status-types`        | `/status-types/{id}`        |
| Saisie         | `/users/{id}/entries`             | `/entries/{id}`             |
| Validation     | `/entries/{id}/validation`        | (pas de modification)       |
| Jour férié     | `/public-holidays`                | (lecture seule)             |
| Règle          | `/teams/{id}/rules`               | `/rules/{id}`               |
| Compteur       | `/users/{id}/counters`, `/teams/{id}/counters` | (lecture seule) |
| Planning       | `/teams/{id}/planning`            | (lecture seule)             |
| Statistiques   | `/users/{id}/statistics`, `/teams/{id}/statistics` | (lecture seule) |

## Paramètres de requête

| URI                                         | Paramètres                                                  |
| ------------------------------------------- | ----------------------------------------------------------- |
| `/teams/{id}/members`                       | `?type=` (interne / prestataire) `&projectId=`              |
| `/teams/{id}/entries`                       | `?from=` `&to=` `&userId=` `&projectId=` `&statusTypeId=` `&state=` |
| `/users/{id}/entries`                       | `?from=` `&to=` `&statusTypeId=`                            |
| `/teams/{id}/status-types`                  | `?active=`                                                  |
| `/teams/{id}/rules`                         | `?active=`                                                  |
| `/teams/{id}/planning`                      | `?year=` `&projectId=` `&userId=`                           |
| `/teams/{id}/counters`, `/users/{id}/counters` | `?year=` `&month=` `&ruleId=`                            |
| `/teams/{id}/statistics`, `/users/{id}/statistics` | `?year=` `&month=` `&projectId=`                     |
| `/public-holidays`                          | `?year=`                                                    |

## Choix à justifier

- Sous un parent, on liste et on crée. Un élément existant se lit, se modifie ou se supprime à sa racine (`/entries/{id}`), pour ne pas dépasser 2 niveaux.
- Une saisie appartient à une personne : on la crée sous `/users/{id}/entries`. Un admin qui saisit pour un membre utilise le même chemin, et `/users/me/entries` sert à la personne connectée.
- `/teams/{id}/entries` sert à l'admin : toutes les saisies de l'équipe, par exemple celles à valider (`?state=non-validee`).
- Les membres d'une équipe sont des utilisateurs : on les crée sous `/teams/{id}/members`, puis on les lit à `/users/{id}`.
- `/teams/{id}/admins` liste et crée les administrations. Un admin qui gère plusieurs équipes en a une par équipe.
- `validation` et `acceptance` sont au singulier : il n'y en a qu'une par parent. Une validation refusée supprime la saisie.
- Planning, compteurs, statistiques et jours fériés sont calculés : on ne peut que les lire (`GET`).
- `/users/me` désigne la personne connectée.
