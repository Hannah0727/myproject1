## Purpose

The homepage discovery area provides interest tags and recent activities as entry points to existing activity flows.

## ADDED Requirements

### Requirement: Homepage provides interest and recent-activity entry points
The system SHALL show existing interest tags and recently created activities with links to their existing activity flows.

#### Scenario: Visitor opens a recent activity
- **WHEN** a visitor selects a recent activity card
- **THEN** the browser opens that activity's detail route.

### Requirement: Homepage keeps shared navigation available
The system SHALL keep the shared navigation available so visitors can enter activity, club, or account flows.

#### Scenario: Visitor uses navigation
- **WHEN** a visitor selects an available navigation action
- **THEN** the browser follows the existing named route for that action.
