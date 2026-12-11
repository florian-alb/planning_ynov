# Étape 2 : arbre des URI

Dérivé des modèles de la base (`server/src/server/models/`), qui font foi. Détail complet dans [planning-api.md](planning-api.md).

```mermaid
flowchart LR
    organisations["/organisations"] --> organisationId["/{id}"]
    organisationId --> orgTeams["/teams"]
    organisationId --> orgAdmins["/admins"]
    organisationId --> orgInvitations["/invitations"]

    teams["/teams"] --> teamId["/{id}"]
    teamId --> teamEmployees["/employees"]
    teamId --> teamProjects["/projects"]
    teamId --> teamRules["/rules"]
    teamId --> teamEntries["/event-entries"]
    teamId --> teamSpecialEntries["/special-event-entries"]
    teamId --> teamPlanning["/planning"]
    teamId --> teamCounters["/counters"]
    teamId --> teamStatistics["/statistics"]

    employees["/employees"] --> employeeId["/{id} ou /me"]
    employeeId --> employeeEntries["/event-entries"]
    employeeId --> employeeSpecialEntries["/special-event-entries"]
    employeeId --> employeeCounters["/counters"]
    employeeId --> employeeStatistics["/statistics"]

    projects["/projects"] --> projectId["/{id}"]
    projectId --> projectParticipants["/participants"]

    entries["/event-entries"] --> entryId["/{id}"]
    entryId --> validation["/validation"]

    invitations["/invitations"] --> invitationId["/{id}"]
    invitationId --> acceptance["/acceptance"]

    events["/events"] --> eventId["/{id}"]
    specialEvents["/special-events"] --> specialEventId["/{id}"]
    specialEntries["/special-event-entries"] --> specialEntryId["/{id}"]
    participations["/participations"] --> participationId["/{id}"]
    rules["/rules"] --> ruleId["/{id}"]
    holidays["/public-holidays"]

    classDef collection fill:#ffffff,stroke:#0f7b66,stroke-width:2px,color:#0f7b66
    classDef item fill:#ffffff,stroke:#2f7ed8,stroke-width:2px,color:#2f7ed8
    classDef sub fill:#ffffff,stroke:#c88a00,stroke-width:2px,color:#111a2e

    class organisations,teams,employees,projects,entries,invitations,events,specialEvents,specialEntries,participations,rules,holidays collection
    class organisationId,teamId,employeeId,projectId,entryId,invitationId,eventId,specialEventId,specialEntryId,participationId,ruleId item
    class orgTeams,orgAdmins,orgInvitations,teamEmployees,teamProjects,teamRules,teamEntries,teamSpecialEntries,teamPlanning,teamCounters,teamStatistics,employeeEntries,employeeSpecialEntries,employeeCounters,employeeStatistics,projectParticipants,validation,acceptance sub
```

Vert : collection. Bleu : un élément. Jaune : ce qui n'existe qu'à travers lui. 2 niveaux au plus.

## Correspondance avec l'inventaire

| Ressource          | Lister / créer                                     | Lire / modifier / supprimer                       |
| ------------------ | -------------------------------------------------- | ------------------------------------------------- |
| Organisation       | `/organisations`                                   | `/organisations/{id}`                             |
| Admin              | `/organisations/{id}/admins` (liste), créé par invitation | `/employees/{id}`                          |
| Invitation         | `/organisations/{id}/invitations`                  | `/invitations/{id}`                               |
| Équipe             | `/organisations/{id}/teams`                        | `/teams/{id}`                                     |
| Membre             | `/teams/{id}/employees`                            | `/employees/{id}`, `/employees/me`                |
| Projet             | `/teams/{id}/projects`                             | `/projects/{id}`                                  |
| Participation      | `/projects/{id}/participants`                      | `/participations/{id}`                            |
| Événement          | `/events`                                          | `/events/{id}`                                    |
| Événement spécial  | `/special-events`                                  | `/special-events/{id}`                            |
| Saisie             | `/employees/{id}/event-entries`                    | `/event-entries/{id}`                             |
| Saisie spéciale    | `/employees/{id}/special-event-entries`            | `/special-event-entries/{id}`                     |
| Validation         | `/event-entries/{id}/validation`                   | (pas de modification)                             |
| Règle              | `/teams/{id}/rules`                                | `/rules/{id}`                                     |
| Jour férié         | `/public-holidays`                                 | (lecture seule)                                   |
| Planning           | `/teams/{id}/planning`                             | (lecture seule)                                   |
| Compteur           | `/employees/{id}/counters`, `/teams/{id}/counters` | (lecture seule)                                   |
| Statistiques       | `/employees/{id}/statistics`, `/teams/{id}/statistics` | (lecture seule)                               |

## Paramètres de requête

| URI                                                    | Paramètres                                                                  |
| ------------------------------------------------------ | --------------------------------------------------------------------------- |
| `/teams/{id}/employees`                                | `?type=` (internal / external) `&role=` `&projectId=` `&active=`            |
| `/teams/{id}/event-entries`                            | `?from=` `&to=` `&employeeId=` `&projectId=` `&eventId=` `&approvalStatus=` |
| `/employees/{id}/event-entries`                        | `?from=` `&to=` `&eventId=`                                                 |
| `/events`                                              | `?active=`                                                                  |
| `/teams/{id}/rules`                                    | `?active=`                                                                  |
| `/organisations/{id}/invitations`                      | `?status=`                                                                  |
| `/teams/{id}/planning`                                 | `?year=` `&projectId=` `&employeeId=`                                       |
| `/teams/{id}/counters`, `/employees/{id}/counters`     | `?year=` `&month=` `&ruleId=`                                               |
| `/teams/{id}/statistics`, `/employees/{id}/statistics` | `?year=` `&month=` `&projectId=`                                            |
| `/public-holidays`                                     | `?year=`                                                                    |

## Choix à justifier

- Hiérarchie : **1 organisation → 0..n équipes → 0..n projets**. Une équipe sans projet est son propre projet : rien n'est stocké, et une règle qui vise l'équipe la couvre.
- Les URI suivent le flux de création : le **super-admin** crée l'organisation (`POST /organisations`) et invite ses admins (`/organisations/{id}/invitations`) ; l'**admin** crée ensuite les équipes (`/organisations/{id}/teams`) et y ajoute les collaborateurs (`/teams/{id}/employees`).
- Sous un parent, on liste et on crée. Un élément existant se lit, se modifie ou se supprime à sa racine (`/event-entries/{id}`), pour ne pas dépasser 2 niveaux.
- Admins et membres sont des employés (champ `role`), lus et modifiés à `/employees/{id}`. `/organisations/{id}/admins` n'est qu'une vue filtrée. Un admin peut exister sans équipe, un membre non.
- Supprimer ce qui casserait des données échoue au lieu de supprimer en cascade : une organisation qui a encore des équipes ou des employés, une équipe qui a encore des employés, un événement encore utilisé par des saisies (on le désactive plutôt).
- Une saisie appartient à un employé : on la crée sous `/employees/{id}/event-entries`. Un admin qui saisit pour quelqu'un utilise le même chemin.
- Une saisie par demi-journée : une journée entière, ce sont deux saisies.
- Les événements spéciaux (astreinte, info…) se posent **à la journée**, dans leur propre collection `/special-event-entries` : ils se cumulent avec les saisies de la demi-journée et entre eux, sans jamais entrer en conflit.
- `validation`, `acceptance` et `planning` sont au singulier : il n'y en a qu'un par parent. Une validation refusée supprime la saisie.
- Planning, compteurs, statistiques et jours fériés sont calculés : on ne peut que les lire (`GET`).
- `/employees/me` désigne la personne connectée.
