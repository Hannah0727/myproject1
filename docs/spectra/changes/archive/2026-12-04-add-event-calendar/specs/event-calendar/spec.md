## Purpose

The event calendar capability gives authenticated users a monthly view of their own group activity schedule within the dashboard. It helps users see events they organize or join without exposing other users' schedules.

## ADDED Requirements

### Requirement: Authenticated users can view their group schedule in the dashboard

The system SHALL render a Sunday-first month calendar in the authenticated user's dashboard. The calendar SHALL show only events with a scheduled start time in the selected configured local month where the user is the event owner or has a registration. Each event SHALL link to its activity detail page, and an event matching both relationships SHALL appear only once.

#### Scenario: User views their own organized and registered events

- **GIVEN** an authenticated user owns one scheduled event and is registered for another scheduled event in December 2026
- **WHEN** the user opens the dashboard for December 2026
- **THEN** both events appear in their date cells

#### Scenario: User has no relationship to an event

- **GIVEN** a scheduled event owned and attended only by another user
- **WHEN** the authenticated user opens the dashboard for that month
- **THEN** the event is not rendered in the calendar

#### Scenario: User both owns and registered for an event

- **GIVEN** an event where the authenticated user is both owner and registrant
- **WHEN** the user opens the dashboard for that month
- **THEN** the event appears once

#### Scenario: Personal event has no scheduled start time

- **GIVEN** an event related to the authenticated user with no start time
- **WHEN** the user opens the dashboard
- **THEN** the event is not rendered in the calendar

### Requirement: Dashboard calendar supports private month navigation

The dashboard SHALL accept `year` and `month` query parameters for the personal calendar and SHALL provide immediately previous and next month links to the same dashboard route. Invalid or out-of-range values SHALL render the current local month. An unauthenticated request to the dashboard SHALL follow the existing login-required redirect behavior.

#### Scenario: User selects the next month

- **GIVEN** an authenticated user viewing December 2026
- **WHEN** the user selects the next-month control
- **THEN** the dashboard displays January 2027 and only that user's January events

#### Scenario: Anonymous visitor requests the dashboard

- **WHEN** an anonymous visitor requests the dashboard
- **THEN** the system redirects the visitor to the login flow

### Requirement: Personal calendar replaces public and external calendar actions

The system SHALL NOT expose a public calendar route, calendar navigation link, external calendar links on event details, or an event `.ics` export route.

#### Scenario: Visitor requests a removed public calendar route

- **WHEN** a visitor requests the former public calendar URL
- **THEN** the request does not resolve to a calendar view

#### Scenario: Visitor views an event detail

- **WHEN** a visitor opens an event detail page
- **THEN** the page does not show Google Calendar or `.ics` actions

### Requirement: Users can manage private calendar entries

The system SHALL allow an authenticated user to create, edit, and delete private calendar entries from the dashboard. A private entry SHALL contain a title and scheduled start time and supports an optional note. The dashboard calendar SHALL render the current user's private entries together with their eligible group events. A user SHALL NOT edit or delete another user's private entry or change group event data through private-entry controls.

#### Scenario: User adds a private arrangement

- **GIVEN** an authenticated user on the dashboard
- **WHEN** the user submits a title and scheduled time for a private entry
- **THEN** the entry appears in that user's calendar month

#### Scenario: User changes their private arrangement

- **GIVEN** an authenticated user owns a private entry
- **WHEN** the user saves updated entry details
- **THEN** the dashboard calendar shows the updated details

#### Scenario: User attempts to alter another user's entry

- **GIVEN** a private entry owned by another user
- **WHEN** the authenticated user requests its edit or delete route
- **THEN** the system does not expose or modify that entry

### Requirement: Dashboard navigation and calendar heading are simplified

The system SHALL omit the `怎麼開始` and `探索類別` links from the primary navigation. The dashboard SHALL present `我的行事曆` as a separate section heading and SHALL present the selected month without that label inside the month-navigation row.

#### Scenario: User views the dashboard header

- **WHEN** an authenticated user opens the dashboard
- **THEN** the primary navigation has no `怎麼開始` or `探索類別` links and the calendar heading is visually separate from the month label

