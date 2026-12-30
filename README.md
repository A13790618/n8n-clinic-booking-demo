# Clinic booking assistant (demo)

An n8n workflow that reads an enquiry from a website form, decides how urgent it is, books a free time and prepares two messages: one for the patient, one for the clinic owner.

This is a demo with made-up data. It was not built for a client, "Harbour Dental" is not a real clinic, and no email or SMS is sent. Built with Claude Code.

![Demo: a normal request, an urgent one, and a time that is already taken](media/demo.gif)

[Download the 45-second video](media/demo.mp4)

![Workflow diagram](media/workflow.png)

## How it works

1. The form sends the enquiry to an n8n webhook. Missing details are refused with a clear reason.
2. The AI (Claude) returns the urgency and a one-line summary.
3. Fixed safety rules run after the AI. They can raise the urgency; the AI can never lower it.
4. The database gives each time to one person only, even if several people ask at the same moment.
5. If the time is taken, the reply offers the three closest free times.
6. If the AI is down, the booking still works and the board says that rules were used.

## Run it (Linux, Docker, Node 22+, Claude Code signed in)

    bash run.sh         # database + n8n, on 127.0.0.1 only
    node server.mjs     # open http://127.0.0.1:8790
    node test/check.mjs # 13 end-to-end checks; run bash run.sh first to reset the data

To use another AI provider, change the "AI reads the message" node. `workflow.json` can be imported into any n8n; it needs a MySQL or MariaDB credential.

## Not included

Sending the messages, a real calendar, sign-in for the owner board, and time zones. A real clinic would need all four, plus a privacy review.
