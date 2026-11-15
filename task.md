# Tasks / Commands

## Chat slash commands

| Command | Description |
| --- | --- |
| `/new` | Start a fresh side chat. With Rich Threads enabled, opens a new side chat; otherwise clears the current conversation history and queued follow-ups. Blocked while a reply is active or if there is an unsaved conversation issue (stop/resolve first). |
| `/clear` | Clear the current chat context. In Rich Threads, if you are in a side chat it switches to the main chat and clears main chat messages/history and queued follow-ups; if you are in the main chat it clears main chat history and queued follow-ups. In local/non-rich mode it clears conversation history and queued follow-ups. Blocked while a reply is active or if there is an unsaved conversation issue (stop/resolve first). |
| `/reset` | Alias for `/new` — starts a fresh side chat (same behavior). |
| `/stop` | Stop the current reply. If nothing is running, reports that there is no active reply to stop. |
| `/help`, `/commands` | Show available chat commands and tips. |
| `/status` | Show chat/session status (mode, ready/loaded/syncing/busy, thread, rich-threads state, queue, message count). |
| `/whoami`, `/id` | Show workspace/profile info (user, mode, ID, agent configured state when available). |

**Usage:** type a command in the chat composer (e.g. `/clear`) and send. Commands are handled locally in the chat UI.
