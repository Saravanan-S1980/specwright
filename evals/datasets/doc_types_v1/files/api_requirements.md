# Clinic calendar sync: requirements

The system shall expose a read-only endpoint that returns a clinic's free slots.
The system shall refresh the calendar at least every 5 minutes.
The system shall return a clear error if the clinic calendar is unreachable.

Non-functional: p95 response under 800 ms.
