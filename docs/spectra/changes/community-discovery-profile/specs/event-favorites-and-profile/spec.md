## Purpose

Favorites and profile information let a signed-in user return to activities they care about and review their participation.

## ADDED Requirements

### Requirement: Favorite an activity
The system SHALL let an authenticated user add or remove one favorite relation for an activity.

#### Scenario: Toggle favorite
- **WHEN** an authenticated user activates the favorite control twice
- **THEN** the first action saves one favorite and the second action removes it.

### Requirement: Manage interests and activity history
The system SHALL let an authenticated user store interest tags and view favorites, participation count, and non-cancelled activity history in the profile area.

#### Scenario: Profile summary
- **WHEN** an authenticated user opens the personal center
- **THEN** the page displays interest tags, participation count, and favorite activity summary.
