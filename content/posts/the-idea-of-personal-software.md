---
title: The idea of "Personal Software"
date: 2026-12-09
source: Blog/personal-software.md
---

I'm not sure if I came up with the term myself or that I read it somewhere, either way it is an obvious name for something that is now ridiculously easy with AI.

I have two personal software project now, one deprecated: [agmux](https://github.com/rjprins/agmux) and [agtk](https://github.com/rjprins/agtk).
You could also name it one project, with agtk as the second  incarnation.

I got started with Claude Code in terminals, and as you wait, you start another one. You find yourself switching between terminals often. You want to know if an agent is done or has questions. You might have 10 sessions going on if you have ADD like me, where every new idea popping up in your mind is a potential session.

Thi is where Agent Development Environments (ADE), agent managers, or whatever you want to name it come up. I've used Cursor for a while, and also tried VSCode with agent chat plugins. Tried Emacs - agent integrations. Tried TUIs like agent-manager.

But there wasn't anything I really liked, so I started agmux in January. A browser-based interface for agent TUIs kept in tmux. Browser based because I wanted to control them from my phone.

There is nothing magic about it. I just asked "build an agent manager that holds sessions in tmux and has a web UI". I did go through some architectural decisions and design steps, but from there on it was asking for tweaks and features. I didn't review a single line of code. But I was using it daily so I could clearly tell what worked and what didn't.

If you are dogfooding such a system daily, all day long, you can develop an almost endless list of features and improvements to add.

So a big part of the design of agmux and agtk is being able to develop it, while working with it. Any update could be applied quickly, without losing work or having to stop coding sessions.

But the amount that is possible just keeps astounding me.

Browser-based terminals are a bad idea. I just kept running in to rendering issues.
And mobile support wasn't actually that important to me (I only really used it during holidays 🙈) So I switched to native GTK-based interface.

And Rust while we are at it. Because why not?

Before starting on agtk, I did look at existing software. I learned about Orca. Which sort of looked like what I wanted. Although it was a bit too strict about worktrees for my taste. Worktrees come second in my flow, for Orca it came first.

That was enough reason for me to create my own project. And I'm happy I did it, because, oh my god, and can make it do whatever I want.

- Poller for Azure Devops to start reviews on new PRs automatically
- Personal Assistant integration, with todo list, agenda and pinned session in the side bar
- Focus mode
- Select-and-comment-to-agent in the file viewer for very quick feedback loops

These are the fancy features, but list goes on and on. This thing is tuned 100% to my liking. And so far, I haven't ran into *any* blockers. Basically everything I ask is possible. In Rust. Immediately.

I cannot recommend this enough. 

