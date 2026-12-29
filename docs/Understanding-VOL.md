# Understanding VOL

Why does my computer have a desktop?

I’ve already got one. It’s underneath the keyboard.

There’s a perfectly sensible answer to this question, and I think it’s worth spending a moment on it before I start removing the furniture.

In 1968, [Doug Engelbart and his colleagues demonstrated a system called NLS][nls]. You could point at a piece of text with a mouse, follow a link to another part of the work and share a view of it with a colleague some distance away. I find it rather lovely that the mouse made its public debut in a demonstration of people working together on the same screen from two different places.

During the seventies, researchers at Xerox PARC used the Alto to explore what a personal computer might be. Smalltalk gave them an environment in which they could build and change their own tools. By 1981, Xerox had a commercial system called the Star, designed for people who worked in offices. Those people already knew what to do with a document, a folder and a filing cabinet. Give them recognisable objects on the screen and they could bring some of that knowledge with them.

One detail in [the designers’ account of the Star][star] has stuck with me. You could print a document by copying it to a picture of a printer.

That’s a remarkably economical bit of thinking. If you already knew how to copy something, the only thing you had to learn about printing was where to put the copy.

I suspect I could now explain a physical filing cabinet to somebody by describing the folders on their computer. Somewhere along the way, the analogy has acquired the ability to work backwards.

## What would we invent twice?

I have a little thought experiment. An alien arrives with a perfectly good computer. We understand one another, we understand the same mathematics, and by some considerable stroke of luck we’ve both independently invented Bluetooth.

Would I recognise anything on its screen?

I’d expect us to have quite a lot in common once we got talking about the work. We might both want to compose a message, change our minds halfway through it and send it to somebody else. I’m less convinced we’d agree on where the message lived, what constituted a program, or why I’d need to open one thing to get at another.

For years I’ve been asking that question of my own computer. Every time I took a familiar piece away, I found I’d made assumptions about the piece underneath it. I got as far as trying to write a graph execution engine, got thoroughly stuck and went to university to study mathematics. This was supposed to be a hobby.

The **Virtual Operating Layer**, or **VOL**, is where that enquiry has taken me. After a fair amount of starting again, I’ve arrived at a question I can actually try to answer.

**What if the operating system could use the same graph to describe a piece of work, run it and let you change it while it’s running?**

## What gets to happen next?

Take the [textbook account of a von Neumann machine][architecture]. Instructions and data live in memory. A program counter identifies the next instruction to fetch. A branch can take execution somewhere else. It’s an extraordinarily useful model, and you can build very sophisticated parallel systems out of machines that work this way.

The desktop came from a different set of decisions. There’s nothing in a processor that insists I have a filing cabinet. Equally, I could get rid of every window on this machine by lunchtime and have changed absolutely nothing about how it computes.

Where I want to depart from that model is in the unit of work the operating layer sees. I want it to be able to ask, *given the work we’ve just done, what can happen next, and where could it happen?*

I call the structure that answers that question a **procedure graph**. A **node** represents a piece of work. A connection tells us where an event or a result can go. The graph makes dependencies explicit. Independent branches can run in parallel, even on different machines. A whole procedure can itself occupy one position in a larger graph, so I can discuss “print this paragraph” at one level and the individual exchanges with a radio at another.

There’s good company in the history of this idea. In 1975, [Jack Dennis and David Misunas described a dataflow processor][dataflow] in which an instruction became eligible to run when its operands arrived. In VOL, a node can also direct execution to another part of the graph. What I want to explore is how far that graph can extend through the operating system, right up to the bit of it you can put your finger on.

I originally called it a *layer* because I wanted to try these ideas on top of an existing operating system. I can investigate a different model of execution on a perfectly ordinary processor. [VOL Zero][zero] has a minimal x86-64 kernel written in Nim and a hosted build for exercising shared parts of the runtime. What follows is the design I’m working towards. There’s a considerable distance between getting a kernel to boot and demonstrating that this is a better way to build a computer.

## The first thing you touch

Imagine switching it on.

You have a pointer and a small **iris**, initially in the bottom right. You can dock it elsewhere. There’s a fairly good chance I can guess what you’re going to click.

The iris opens. Around it, a few controls bubble out with pictures and names. You might see tools for writing, sound, lighting and the system itself. Choose one and you’ve started a graph. The choices that follow belong to the thing you’ve just started. Once you know the trick, you can double-click an empty patch of the workspace and start a task there.

I can offer a little guided session to get you going. I’d be rather disappointed if you had to sit through a lecture on graph theory before you could type.

The screen gives you a movable view into a potentially infinite workspace. The relationships you build there form the graph that VOL will execute. The mouse gets to point because it’s quite good at pointing. A thumbstick on a joypad should have exactly the same standing. Why should one have to pretend to be the other?

Suppose I use the iris to start writing this article. As far as I’m concerned, I’ve pressed a key and a letter has appeared. Underneath, I can treat the edits as a stream of data that happens to be text. One part of the graph maintains the current wording. Another lays it out on screen. I could attach a word counter to the same stream and remove it again without disturbing the sentence.

Now I’d like a paper copy of this paragraph.

## Following the paragraph

Let’s give our alien a small Bluetooth printer and follow one possible route through VOL.

I select the paragraph and ask for a copy. I’m quite happy for you to keep the Star’s printer icon. What interests me is what happens on the other side of it.

The request enters the graph as an event. The node that raised it puts the event on the bus, the shared channel through which events travel. Its branch can carry on with other work. It doesn’t need to know the address of a Bluetooth driver or even which machine has the radio. The graph determines where the event can go.

So far we’ve got a description of a perfectly good computer doing absolutely nothing. Something has to take a step.

The **stepper** follows a pointer to a node, passes that node’s work to an executor and puts the result back where the graph can use it. A result might supply data for another node, redirect the stepper or leave a branch waiting for an event. That small act, repeated across the graph, is what I mean by computation in VOL.

Here’s a possible print procedure, with the error paths left out for a moment.

```mermaid
flowchart TD
    A["Copy this paragraph"] --> B["Prepare the page"]
    A --> C["Open the Bluetooth connection"]
    B --> D["Send when both are ready"]
    C --> D
    D --> E["Wait for a reply"]
    E --> F["Close the connection"]
    F --> G["Return the result"]
```

I can prepare the page while the radio establishes a connection. I need both before I can send anything. While that branch waits for a reply, the writing graph can take another keystroke.

In fact, while we’ve been waiting for the printer, I’ve changed the paragraph.

Which version have I printed?

I’d say the one I selected when I asked for a copy. That means the print branch needs a stable version of those words. A reference to whatever happens to be on screen when the printer wakes up could give me quite a different article. The little word *copy* has just told us something important about the memory model.

## Where’s the computer?

The printer is beside me. The machine I’m typing on has no Bluetooth radio. Another machine in the room does.

In the [procedure graph design][procedure], a branch can declare what it needs. If a suitable machine in the mesh can reach this printer and has the authority to use it, VOL could hand that machine the part of the graph that deals with the radio. It could carry out the exchange and send the result back into the waiting graph.

A handoff like that gives me an interesting decision to make as a developer. I could pass a reference back to the selected version of the text. If the remote branch keeps following that reference across the network, I may have invented an exceptionally expensive way of reading a paragraph. Or I could send the prepared page along with the branch. In this case I already know which version I want and what it’s going to need.

I’ve been rather casual about saying *could*. A machine advertising a Bluetooth radio tells me very little about whether I’m entitled to use it, and even less about whether I’m happy for that machine to read my letter.

## Who owns the connection?

I can be the person using a graph without being its owner.

In my model, **graph zero** is the root. Lower indices sit closer to the root and carry greater authority. User work lives several levels down. The system, an application or a subgraph can build connections within the authority its owner has given it. To reach a protected operation higher up, a request has to pass through the intervening gateways. Knowing the number of a more privileged graph doesn’t give me the right to execute anything there.

I’d like to be able to give a printing procedure the selected paragraph and the use of one printer, for this job. What possible reason would it have to read the paragraph above it?

There’s a useful comparison here with [capability-based systems][capabilities], where a reference can carry specific rights to an object. The test for VOL is whether the runtime can enforce those limits even as a running graph changes its own connections. If the printing procedure can simply give itself a route back to the rest of my writing, my rather beautiful diagram is of very little comfort.

Now suppose a gateway refuses the request.

In the event model I’m describing, the refusal can itself be an event. The developer can provide an error-handling node and a route back to the work that needs the answer. Without a matching route the event dies there. The stepper has no receiving node to execute. As far as the original sender is concerned, nothing came back.

That’s quite reasonable for an announcement nobody happens to be listening for. It’s a dreadful answer to *Did you print my letter?*

For an operation like this I’d want an explicit way to report success, refusal or uncertainty. I want one place to look for that answer, without a pop-up stealing my keyboard focus. The iris knows which task I’m dealing with. It can change colour and give a small shiver, and I can open it to see what needs my attention. My sentence stays where it is. I’d like to keep the privilege of interrupting my writing for myself.

## I’m going to bed

By now I’d quite like to pause the whole business and go to bed.

Imagine I stop halfway through a sentence. In the morning the cursor resumes blinking between the same two characters. You’d be quite entitled to point out that your computer can hibernate. What interests me is what I’d have to preserve if pausing were an ordinary operation on a graph.

I need the words and the position of the cursor. I also need to know where the stepper had got to, which results were already available and which branches were waiting for something to come back. If the machine with the Bluetooth radio has disappeared overnight, I should still be able to finish my sentence. If I wasn’t printing anything, why would I even need to be told it had gone?

The printer, unfortunately, didn’t go to bed when I did.

It may have printed the page just before the connection vanished. If I resume by repeating the last step, I might get two copies. If I assume it succeeded, I might get none. I can freeze my graph. I can’t freeze the room.

That’s one of the problems I want VOL to answer. How much can the system quietly put back together, and at what point does it owe me an honest *I don’t know*?

## Why go to all this trouble?

You could implement every visible part of my example on an existing operating system. In fact, I’d encourage you to try. It gives us something sensible to compare against.

My hypothesis is that making the procedure graph a native part of the operating layer could make three things easier to achieve.

I think VOL could be **safer**. I’d give the print branch one paragraph and test whether it could acquire the rest of the document, even after a handoff or a change to the graph.

I think applications could be **easier to build**. I’d give a developer the working print procedure and ask them to add a local preview. How much of the existing procedure must they understand, change and test again?

And I think VOL could be **faster**. I’d compare the time from selecting the paragraph to sending the page against a well-written asynchronous implementation on the same hardware. Both versions get to prepare the page and open the connection concurrently. I have to count the cost of stepping, routing, moving data and joining the results. If the graph takes longer, I’d quite like to know where the time went.

I might be right about one of those things and spectacularly wrong about the other two.

What keeps me interested is that I started with a question about a desk and ended up needing to know whether a single paragraph could travel to another computer, carry just enough authority to do its job, and leave me free to change my mind halfway through a sentence.

I think the people who built the Star got something rather wonderful right. They let me point at a document and say, in effect, *I’d like a copy over there*.

I’d like to be able to point at the work of making that copy, too.

[nls]: https://dougengelbart.org/mousesite/1968Demo.html
[star]: https://staff.fnwi.uva.nl/b.bredeweg/papers/xeroxstar/
[architecture]: https://www.cs.princeton.edu/courses/archive/spr04/cos217/reading/ProgrammingGroundUp-1-0-booksize.pdf#page=15
[dataflow]: https://www.cs.cmu.edu/~15740-f20/papers/dennis-75.pdf
[zero]: https://github.com/Strangemother/vol-zero/blob/main/docs/README.md
[procedure]: https://github.com/Strangemother/vol-zero/blob/main/docs/scratch/historical-core/desktop-docs/core/Procedure%20Graph.md
[capabilities]: https://docs.sel4.systems/Tutorials/capabilities.html
