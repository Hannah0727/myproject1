## Purpose

The account-email-verification capability verifies email ownership for password-based registrations before an account can be used. It delivers account and event notification emails through Resend with a branded invitation-style verification message.

## ADDED Requirements

### Requirement: Password registrations require verified email ownership

The system SHALL require an email address during password-based signup and SHALL send an email verification link to that address. A user whose primary email address remains unverified MUST NOT authenticate through the password login flow. A valid verification link SHALL mark the address verified and allow the user to continue to the login flow. An expired or invalid link SHALL present a clear next step to request another verification email.

#### Scenario: New user verifies a registration email

- **WHEN** a visitor submits a valid password signup with an email address
- **THEN** the system creates an unverified account and sends that address a verification email containing a confirmation link
- **AND** the visitor cannot log in with that account until the link is confirmed

#### Scenario: User follows a valid verification link

- **WHEN** the owner of an unverified account opens a valid confirmation link
- **THEN** the system marks the account email as verified
- **AND** the system directs the user to a clear post-verification sign-in or success destination

#### Scenario: User follows an expired or invalid verification link

- **WHEN** a visitor opens an expired or invalid confirmation link
- **THEN** the system does not mark an email as verified
- **AND** the response explains that a new verification email can be requested

### Requirement: Outbound account and event emails use Resend

The system SHALL deliver django-allauth account emails and activity-registration confirmation emails through the Resend Email API using the configured Resend sender address. The delivery request MUST include the recipient, subject, plain-text body, and an HTML body whenever the originating message provides HTML content. The system MUST NOT report a message as sent when required Resend credentials are absent or Resend rejects the request.

#### Scenario: Account verification email is delivered

- **WHEN** django-allauth sends a registration verification email
- **THEN** the system submits one authenticated Resend API request using the configured sender and the registering email address
- **AND** the request contains both the verification message text and its HTML alternative

#### Scenario: Activity registration confirmation is delivered

- **WHEN** a signed-in user successfully registers for an activity
- **THEN** the system sends the existing confirmation information through the common Resend delivery interface
- **AND** the recipient, activity name, time, and location remain represented in the message

#### Scenario: Resend delivery is rejected

- **WHEN** Resend returns an unsuccessful response for a non-silent email send
- **THEN** the system surfaces a delivery failure to the calling flow
- **AND** the system does not treat the email as delivered

### Requirement: Verification email provides a simple Traditional Chinese message

The registration verification email SHALL provide a Traditional Chinese subject and a simple plain-text message containing the confirmation URL. The message MUST explain that verification activates the account and that an invalid or expired link requires a new verification email.

#### Scenario: Recipient views the verification email

- **WHEN** a new registrant opens the verification email
- **THEN** the email explains how to activate the account and displays the confirmation URL
- **AND** the email includes an expiry or invalid-link notice

#### Scenario: Recipient views a plain-text verification email

- **WHEN** a mail client does not render HTML
- **THEN** the recipient receives Traditional Chinese text explaining how to activate the account
- **AND** the text includes the same confirmation URL

### Requirement: Verification flow communicates next steps in Traditional Chinese

The system SHALL present Traditional Chinese guidance after signup, after successful confirmation, and when a confirmation cannot succeed. The signup-complete state SHALL direct the registrant to check their inbox and use the verification link. The recovery state SHALL expose the existing verification-email resend path without requiring a new account registration.

#### Scenario: User completes signup before opening email

- **WHEN** a visitor finishes a password signup that requires verification
- **THEN** the system displays that an activation invitation was sent to the supplied email address
- **AND** the system provides a path to request another verification email

