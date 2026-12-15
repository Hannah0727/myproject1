## Context

This change records implemented club, profile, and monthly award behavior.

## Goals / Non-Goals

**Goals:** Member-gated clubs, durable monthly podium awards, and profile identity.

**Non-Goals:** Payments, automatic photo moderation, and public club content.

## Decisions

### Monthly podium snapshots
Awards are written once for the previous calendar month on the first day of the next month so later activity cannot alter earned medals.

### Member-only club access
Approved membership or leadership is required for club content and club event registration.

## Implementation Contract

Users SHALL create clubs and submit join requests. Leaders SHALL approve or reject requests. Club content and club events SHALL reject non-members. The monthly job SHALL persist at most one rank 1, 2, or 3 award per user and club per month. Profiles SHALL show active clubs and saved awards. Verification SHALL cover authorization, scoring, migrations, and rendered profile data.

## Risks / Trade-offs

[Monthly data is sparse] → show an empty state until a podium exists.
