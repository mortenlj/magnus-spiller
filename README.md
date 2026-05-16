Magnus Spiller
==============

Magnus Spiller is a mini application that helps my son "prepare" my laptop for his gaming sessions.
It will ensure that some applications are not running, such as:
- Work VPN
- Mail clients
- Chat clients that I use for work
- Coding tools (IDE, AI agent, etc.)
- ... others

At the same time, it will inhibit the screensaver until closed or the screensaver is actively started.
If the screensaver is started, behave as if the application was closed.

## Design

The application has a simple main window that just presents some information and a big "End gaming session" button.
In the background, it will constantly run a series of checks to detect and close (send SIGTERM) "banned" processes.
It will also obtain a screensaver inhibition, and attempt to detect if xscreensaver has locked the screen anyway.

## AI tools

This application has been made with the help of AI.
