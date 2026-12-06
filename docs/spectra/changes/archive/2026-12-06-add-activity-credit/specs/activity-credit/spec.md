## Purpose

The activity-credit capability records attendance and structured feedback after scheduled group events. It makes a member's participation and organizing history visible through defined, privacy-preserving metrics so organizers and participants can make informed decisions.

## ADDED Requirements

### Requirement: Cancellations retain an auditable participation record

The system SHALL retain a signed-in user's registration after cancellation with a cancelled status and cancellation timestamp instead of deleting it. A cancelled registration SHALL not consume capacity, appear as an active participant, or qualify either party for post-event attendance confirmation or feedback. A user SHALL remain unable to create more than one registration record for the same event.

#### Scenario: A participant cancels before an event

- **GIVEN** an authenticated participant has an active registration for an event
- **WHEN** the participant cancels the registration
- **THEN** the registration is retained as cancelled with the cancellation time
- **AND** the event has one available capacity place if it was previously full
- **AND** the participant cannot create another registration record for that event

### Requirement: Organizers confirm participant attendance after the event begins

The system SHALL allow only the event owner to mark each active signed-in participant as attended or no-show from the event start time through seven days after that time. The system SHALL reject attendance confirmation before the event start, after the seven-day deadline, by a non-owner, or for a cancelled registration. A no-show SHALL count as an attendance outcome even when the participant submits no feedback.

#### Scenario: Organizer records a no-show during the confirmation window

- **GIVEN** an event started two days ago and has an active signed-in participant
- **WHEN** its owner records the participant as a no-show
- **THEN** the system stores one no-show outcome for that participant and event

#### Scenario: Unauthorized or late attendance confirmation is rejected

- **GIVEN** a participant attempts to change another participant's attendance, or an owner submits after the seven-day deadline
- **WHEN** the attendance form is submitted
- **THEN** the system does not create or alter an attendance outcome
- **AND** the activity detail presents a clear unavailable state

### Requirement: Eligible event counterparts exchange one structured evaluation

For each active signed-in registration, the event owner and the participant SHALL each be able to submit at most one evaluation during the seven days after the event begins. The owner's evaluation SHALL include the participant's attendance outcome and a binary cooperation result. A participant who the owner has marked attended SHALL be able to submit an evaluation of whether the event occurred as arranged and whether organizer communication was smooth. The system SHALL reject evaluation submission from cancelled participants, no-shows, unrelated users, before event start, after the deadline, and attempts to overwrite a submitted evaluation.

#### Scenario: Attended participant and owner submit their evaluations

- **GIVEN** an owner has marked a participant attended for an event that started yesterday
- **WHEN** the owner submits the participant evaluation and the participant submits the organizer evaluation
- **THEN** the system stores exactly one evaluation in each direction
- **AND** a second submission from either direction does not overwrite the stored evaluation

#### Scenario: No-show participant cannot evaluate the organizer

- **GIVEN** an owner has marked a participant as a no-show
- **WHEN** that participant submits an organizer evaluation
- **THEN** the system does not create an evaluation

### Requirement: Counterpart evaluations remain private until the reveal condition

The system SHALL reveal counterpart evaluation content only after both directions for the same active registration have been submitted, or after the seven-day evaluation deadline has passed. Before either condition, the activity detail SHALL show submission status without exposing the submitted evaluation content to the counterpart. An evaluator SHALL always be able to see their own submitted evaluation.

#### Scenario: One-sided evaluation remains hidden before the deadline

- **GIVEN** an owner submitted an evaluation for an attended participant and the participant has not submitted one
- **WHEN** the participant opens the activity detail before the seven-day deadline
- **THEN** the participant sees that an evaluation is pending or submitted without its content

#### Scenario: One-sided evaluation is revealed after the deadline

- **GIVEN** an owner submitted an evaluation for an attended participant and the participant did not submit one
- **WHEN** the seven-day evaluation deadline has passed
- **THEN** the participant can view the owner's submitted evaluation content

### Requirement: Public activity credit summary uses explainable bounded metrics

The system SHALL expose a public activity credit summary for a signed-in user from activity detail identity links. The summary SHALL show completed participations, attendance rate, recent cancellation rate, and organized event count together with their definitions. Completed participations SHALL count only registrations confirmed as attended. Attendance rate SHALL use confirmed attended registrations as its numerator and confirmed attended plus no-show registrations as its denominator. Recent cancellation rate SHALL use cancelled registrations from the preceding 90 days that occurred less than 24 hours before event start or after event start as its numerator, and those late cancellations plus active registrations for events that have started in that period as its denominator. Organized event count SHALL count events owned by the user whose start time has passed. A metric with a zero denominator SHALL display insufficient data instead of zero.

#### Scenario: Summary excludes timely cancellations and unknown attendance

- **GIVEN** a user has one attended registration, one no-show, one cancellation 48 hours before event start, and one cancellation 2 hours before event start during the preceding 90 days
- **WHEN** a visitor views the user's activity credit summary
- **THEN** completed participations is 1
- **AND** attendance rate is 50 percent
- **AND** recent cancellation rate is 100 percent
- **AND** the cancellation made 48 hours before event start is excluded from the cancellation calculation

#### Scenario: Summary shows insufficient data without a denominator

- **GIVEN** a user has no confirmed attendance outcomes and no qualifying recent cancellations or started active registrations
- **WHEN** a visitor views the user's activity credit summary
- **THEN** attendance rate and recent cancellation rate display insufficient data

