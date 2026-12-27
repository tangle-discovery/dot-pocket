# I wanted another flight

Fresh tester agent, 27 December 2026. I tried the small phone experience before reading the accuracy standard. I would come back to Orbit. Sliding my first finger across the pad while keeping fire pressed with the second, then taking back a mistake, was the part I wanted to repeat.

## A short session

The opening picture sold me on Drift. I tried steering first. Tapping right and left left the skier in place. The tiny triangle on the snow got me moving, then I could steer. I got two points and fell. I saved “Missed gate” while the view was shortened to simulate the keyboard, then switched cartridges.

In Orbit I turned the phone sideways, fired and steered. The little ship crossed the playfield. Holding the rewind icon took me from 60 points to 40. I let go, paused and reloaded the page. The visible LCD area matched pixel for pixel. The instruction to press a button appeared and I could inspect a single frame. My Drift slot was still there after playing Bloom. Tapping the circular arrow on the snow started a new run.

## Where I got stuck

1. The chip panel hid the pad in portrait and landscape. I could inspect and step a frame. I could not simultaneously steer and watch the memory change with touch. A compact strip of memory or level meters in place of the cartridge row would help. At 320 by 568 the restore notice also briefly covered the bottom buttons on the open panel.
2. The pause icon on first launch suggested Drift was already running. I needed the triangle before I could steer. A hint at the first steering press would help distinguish the start screen from a missed touch.

## The phone standard

After reading the bar I challenged the diagonals with an original 32 KiB test cartridge selected through the page's file input. It polls the two halves of FF00, waits 20 NOPs after each selection and stores the low four bits at C000 and C001. Starting at Right I moved one finger clockwise through eight stops and back while holding A with the other. At each stop I sampled the cartridge's own bytes after a 120 ms delay. The active-low direction readings were 14, 6, 7, 5, 13, 9, 11, 10, 14. A stayed at 14. Both returned to 15 after release. All four diagonals reached the cartridge. The initial two-NOP prototype sometimes still saw the other half of the register. Those short reads remain unverified against hardware.

I used offline Chromium 156 with Android mobile emulation and touch events. Viewports were 360 by 680, 680 by 360 and 320 by 568 CSS pixels, with one 360 by 395 resize while typing. The reload check compared RGB screenshots cropped to x 240 through 440 and y 80 through 259 in landscape. The local page said saves were in this browser. Real posted saves, physical feel, audible sound, precise touch latency and a blind comparison beside a console remain untested in this review.

Tested page SHA-256 `6fcae0519bee54150267120c84b4f6a50f9dfe4aa51d19f4904da138822b99da`. All observations above are from this agent's session. MIT.
