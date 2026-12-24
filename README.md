![Two small boards: one nearly there, one lying about it](docs/img/banner.png)

# Two small boards

I write software for robots. In September 2026 I wanted to know what it's like on the other side of the connector, so I drew two circuit boards.

**Neither has been made.** One's close. The other has a very confident document saying it's finished, and I'd like to talk about that.

| | [The carrier](carrier) | [NavPuck](navpuck) |
|---|---|---|
| What it's for | Puts a BNO085 motion sensor beside a XIAO ESP32-S3, so I can stop wiring them together with hope | A round 60 mm thing for your pocket that knows where it is |
| Drawing (KiCad's electrical check) | 0 errors | 0 errors |
| Board (KiCad's layout check) | **18 errors, 3 loose wires** | **182 errors, 73 loose wires** |
| Could you order it? | Not yet | Please don't |

Counted on 24 December 2026 with KiCad 10.0.9. [Check it yourself](#check-it-yourself); it takes ten seconds.

## The carrier

![The carrier board: USB-C at one end, a XIAO's footprint at the other, and the motion sensor tucked in beside it](docs/img/bno085-xiao.png)

Power comes in through the USB-C socket. It goes two ways: straight to the XIAO, which has its own regulator, and through a small filter and a 3.3 V regulator that feeds *only* the motion sensor. A sensor that measures tiny movements shouldn't share its supply with a radio. It's like trying to weigh sugar on a washing machine.

It went from an empty folder to a placed board in one night: 02:03 to 07:21, 13 commits. They're all still in the history here.

### The pin I got backwards

The BNO085 can talk three different ways, and it has a pin for one I wasn't using. Pin 18, `H_CSN`: "SPI chip select, **active low**".

I tied it to ground and wrote a note saying that was *"correct-or-harmless"*. Low means *selected*. I'd wired it permanently to "yes, you, I'm talking to you", in a language nobody was going to speak.

[`abb4a76`](../../commit/abb4a76) ties it to 3.3 V instead. It probably never mattered in this mode. But the note was wrong, and wrong notes get copied.

### What's stopping it

- In 14 places, two parts are crowding each other. The chip and its little resistors want more room.
- 4 holes are too close to copper.
- 3 connections haven't been drawn yet.

That's an evening. It's just an evening I haven't had.

## NavPuck

![NavPuck: a round green board with labels and pads spread to its very edge](docs/img/navpuck.png)

The idea: an ESP32-S3, GPS, the same motion sensor, a battery and its charger, all on a disc the size of a biscuit. You put it in your pocket and it knows which way you're facing.

Look at the top of the picture. Some of the pins are hanging off the edge of the world.

[Its design document](navpuck/docs/DESIGN.md) says this:

> **Manufacturability** — KiCad DRC (headless) passes with 0 errors

It does not. It has 29 short circuits. In five places, two wires cross on the same layer, as if one of them would jump.

What happened is that the *schematic* passed, honestly, with 0 errors. The document was written while the board was still coming, and nobody went back. The sentence stayed. I've left it there, because it's the most useful thing in the repo.

> A drawing can be right about what connects to what, and a board can still be wrong about whether it fits.

## What I'd tell somebody starting

1. **There are two checks.** One reads the drawing and one reads the board. Passing the first says nothing about the second.
2. **Read the word "active".** Half the pins on a chip mean yes when they're low.
3. **Don't write "passes" in a file.** Write the command that proves it. A command can't get out of date and still sound sure of itself.

## Check it yourself

```bash
kicad-cli sch erc --severity-error carrier/bno085-xiao.kicad_sch
kicad-cli pcb drc --severity-error carrier/bno085-xiao.kicad_pcb
kicad-cli pcb drc --severity-error navpuck/navpuck.kicad_pcb     # sit down first
```

You need KiCad 10. The pictures come from `kicad-cli pcb render`. The XIAO, the BNO085 and most of NavPuck's parts have no 3D model here, so you're seeing bare pads where they'd sit.

## What's where

```
carrier/     the BNO085 + XIAO ESP32-S3 board
  design-notes.md     every decision, and the page of the datasheet it came from
  firmware/bringup/   a small sketch that asks the sensor its name. It compiles. It's never met the sensor
  tools/              Python that draws the schematic, places parts and guards the antenna
navpuck/     the round one, with its parts list and its optimistic document
```

I drew these with coding agents doing a lot of the typing, which is one more reason to run the checks and not read the claims.

## Licence

[MIT](LICENSE) for what's mine. The XIAO symbol and footprint in `carrier/libs` are Seeed Studio's, from their KiCad library, and stay theirs.

By [Fahim Faisal](https://fh1m.me), Dhaka.
