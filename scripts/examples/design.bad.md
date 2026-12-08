# Design: payments endpoint

## Overview
We will add a payments endpoint that is fast and scales infinitely. It is a simple service that talks to the bank and the pricing service.

## Endpoints
- POST /payments/create charges a card.
- GET /payments returns all payments for the customer.

## Data
The payments table has an id, an amount stored as a float, and a status. Some columns still TBD.

## Dependencies
The bank API has no timeout set. We retry until it works, so a failed charge is retried forever. Pricing uses the default client settings.

## Access
Authenticated users can read and update payments. The admin page uses password: changeme-example for now.

## Consistency
We are eventually consistent, so the ledger may lag. We will optimize later.

## Operations
Monitoring and alerts we will add later. Logs go to a file.

## Rollout
We rename the column amount to amount_minor in the same deploy as the new code. Rollback is figure it out later.

Best-effort duplicate protection on charges.
