# MAXmade 7.0.6.MAX42

## What's new since MAX33

- **Choose your startup screen.** Open **Settings → System → page 2 → Startup** to select **Last source** (default) or **Main menu**. MediaNav can reopen FM/AM, USB or Bluetooth audio after a full restart.
- **Adjust USB startup wait.** Choose **6, 12, 18 or 30 seconds** (default 18). Both settings are saved on the unit.
- **USB playback and resume.** Fixed track-change stalls, misleading codec errors and USB playback-position saving. The player remembers the previous track and position across normal shutdowns. Changes to other files on the same stick should preserve resume if the saved track still matches.
- **Driving Eco².** Corrected first-generation vehicle data routing for the reported trip and coaching problem.
- **Bluetooth artwork.** Improved Android album-art compatibility while retaining the existing iPhone artwork fix.

This cumulative release includes the work from MAX35 through MAX42.

## Download and installation

Download **[upgrade.lgu](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/releases/download/7.0.6.MAX42/upgrade.lgu)** and follow the [installation guide](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#before-you-start) for first-generation MediaNav. Keep power and the USB stick connected throughout the update, including any subsequent restarts. Confirm **7.0.6.MAX42** on the system version screen before removing the update stick.

The original tester ZIP is also available with its test plan and checksums. Both downloads contain the exact same firmware. Already running that MAX42 test build? You're already up to date.

## Community credits ❤️

A huge thank you to **@gotta91**! Your repeated in-car testing on your 2015 Clio IV, detailed shutdown/startup logs, USB track-change and resume experiments, and thoughtful startup-setting suggestions directly shaped this release. You helped us turn the USB problems into reproducible cases, provided feedback across several test builds, and confirmed FM and USB resume on MAX41. [#70](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/70) · [#78](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/78)

- **@darknessguto-wq** — detailed Driving Eco² investigation and confirmation of Eco² trip recording and Android Spotify artwork on MAX35. [#74](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/74)
- **@mulhollandmartin-arch** — MAX35 Spotify artwork and Captur feedback. [#74](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/74)
- **@96mwalker-jpg** and **@TamtamHero** — original missing-cover-art reports and follow-up. [#70](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/70)
- **@Nikitos-pilisos**, **@createston** and **@pp3aho-it** — USB track-switching reports and vehicle-specific feedback. [#64](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/64) · [#66](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/66)
- **@emstoica** — earlier iPhone album-art fix carried forward from MAX32.

Thank you to everyone who reported problems, shared logs and tested these builds!

## Scope and limits

All **329 offline checks** passed for MAX42. Both MAX33 and MAX42 contain 1,921 payload files, of which 1,912 are byte-identical. MAX35, MAX39 and MAX41 include community-confirmed improvements on individual vehicles. The new MAX42 settings and their persistence, edited-stick resume and Bluetooth startup still await a complete in-car report. The maintainer has approved publication as the main release.

MICOM Test restarts (#53), clock (#80), hands-free audio (#10), graphics on some units (#81), Bluetooth reconnection (#85) and phonebook (#86) remain open. Please report any regression with your vehicle, installed version and Debugging logs.

**SHA-256 (upgrade.lgu):** `e47342004afb948244dd7dd147834d409706fda79f5936fb6453832869596325`

**SHA-256 (tester ZIP):** `ee04ffe423606d8997f22fefe7676a24c4b7f1ddf10379582851392bda8a1a7f`


## Release evidence

- [Package and offline verification summary](VERIFICATION.json)
- [Full payload member plan](member-plan.json)
- [Comparison with MAX33](public-baseline-comparison.json)
- [Test plan](TEST-PLAN.md)
- [Checksums](SHA256SUMS.txt)

The original MAX42 prerelease was promoted using the unchanged LGU. The existing tag identifies the repository snapshot originally used for that tester release. The attached artifact and checksum identify the firmware bytes. The local development source tree retains the MAX35 through MAX42 build stages.
