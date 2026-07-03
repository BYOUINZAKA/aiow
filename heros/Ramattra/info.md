# Ramattra - Info

> 资料更新时间：2026-07-03

## Base Stats

- **Role**: Tank
- **Sub-Role**: Stalwart
- **Health**: 275 (Open queue) / 425 (Role queue) / 350 (6v6)
- **Armor**: 100
- **Perk level up**: 1,820 XP (Minor) / 4,550 XP (Major)

## Abilities

### Passive Abilities

#### Role: Tank

- **Type**: Passive Ability
- **Effect**: Less ultimate given by healing and damage received. Increases base health in Role Queue game modes.
- **Health**: +150
- **Additional details**:
  - Ultimate charge and perk progress generation from damage and healing dealt to heroes with the Role: Tank passive is reduced by 40%.
  - All tanks have 150 more health in Role Queue. The amount of armor and/or shields remains the same.
- **6v6 details**:
  - No longer grants increased base health.
  - Ultimate charge generation reduction reduced from 40% to 20%.

#### Sub-Role: Stalwart
- **Type**: Passive Ability
- **Effect**: Reduces knockbacks and slows received.
- **Movement slow**: -40% received
- **Knockback Mod.**: -40% received
- **Additional details**:
  - Reduces the speed of knockback and the effectiveness of slowdown effects received by 40%.

### Weapons

#### Void Accelerator
- **Key**: LMB
- **Type**: Weapon (Omnic Form)
- **Effect Type**: Projectile
- **Effect**: Fire a stream of projectiles.
- **Damage**: 5
- **Headshot**: ✓ (x2)
- **Rate of fire**: 25 shots/s
- **Ammo**: 100
- **Reload time**: 1 second
- **Projectile speed**: 80 m/s
- **Projectile radius**: 0.15 meters
- **Spread**: None
- **Interactions**: Ignores barriers, Ignores Defense Matrix/Kinetic Grasp, Ignores Deflect/Javelin Spin, Ignores damage boosts, Ignores Amplification Matrix
- **Keywords**: critical, travel time
- **Additional details**:
  - Damage per second: 125 (100 overall w/ reload)
  - Exclusive to Omnic form.
  - No damage fall-off.

#### Pummel
- **Key**: LMB (Nemesis Form)
- **Type**: Weapon (Nemesis Form)
- **Effect Type**: Melee Projectile
- **Effect**: Punch, creating a wave of piercing energy with every swing.
- **Damage**: 65
- **Headshot**: ✕
- **Rate of fire**: 1.67 shots/s
- **Ammo**: ∞
- **Max. range**: 10 meters
- **Projectile speed**: 105 m/s
- **Projectile radius**: 0.575 meters
- **Spread**: None
- **Interactions**: Ignores barriers, Ignores Defense Matrix/Kinetic Grasp, Ignores Deflect/Javelin Spin, Ignores damage boosts, Ignores Amplification Matrix
- **Keywords**: melee, piercing, strong projectile
- **Additional details**:
  - Damage per second: 108.33
  - Exclusive to Nemesis form.
  - Punches pierce enemies and barriers. Also damages the barriers when passing through them.
  - Damages enemies behind Zarya's Particle Barrier and Projected Barrier, but not the enemy affected by it.
  - Pummel is not reflected when blocked by Deflect.
  - Does not damage enemies through terrain or terrain-like objects, like Mei's Ice Wall or Tree of Life.
  - Quick Melee cancels the recovery animation of Pummel.

### Special Abilities

#### Void Barrier
- **Key**: RMB
- **Cooldown**: 12 seconds
- **Type**: Ability (Omnic Form)
- **Effect**: Create a barrier at the targeted location.
- **Barrier health**: 1000
- **Cast time**: 0.03 + 0.5 seconds
- **Duration**: 4 seconds
- **Max. range**: 35 meters
- **Keywords**: barrier, deployable
- **Additional details**:
  - Exclusive to Omnic form.
  - Hold to target. While targeting, a line on the floor is generated that shows the player where the barrier will be drawn when the button is released.
  - Targeting can be canceled by pressing Primary Fire or Escape.
  - Only one barrier can be active at a time. Creating a new one replaces the previous.
  - A new barrier cannot be created near the location of an active Void Barrier.
  - Ability is stationed wherever it's placed. So, if placed on top of a temporary or moving surface, like Ice Wall or the Payload, it will remain in midair, even after the surface expires or moves.
  - Ability cooldown begins the moment the barrier is placed, similar to Barrier Projector.
- **6v6 details**:
  - Cooldown increased from 12 to 16 seconds.

#### Ravenous Vortex
- **Key**: E
- **Cooldown**: 11 seconds
- **Type**: Ability (both forms)
- **Effect Type**: Projectile Area of effect
- **Effect**: Fire a sphere of energy that creates a slowing vortex on the ground, slowing and pulling down enemies. Re-activate to detonate early.
- **Damage**: 15 (explosion damage) / 23.3 per second / 70 total
- **Headshot**: ✕
- **Cast time**: 0.5 + 0.4 seconds
- **Duration**: 3 seconds
- **Radius**: 4 meters
- **Height**: 10 meters
- **Movement speed**: 12 m/s (gravity)
- **Movement slow**: -40%
- **Projectile speed**: 30 m/s
- **Interactions**: Ignores barriers, Ignores Defense Matrix/Kinetic Grasp, Ignores Deflect/Javelin Spin, Ignores damage boosts, Ignores Amplification Matrix
- **Keywords**: area of effect, armor piercing, barrier collide, travel time
- **Additional details**:
  - Available to both forms.
  - The projectile must hit the ground to activate.
  - The projectile is blocked by barriers, but the AoE is not.
  - The projectile bounces off of objects and walls, but passes through heroes.
  - The projectile can be negated by Defense Matrix, Javelin Spin and Kinetic Grasp and reflected by Deflect before it lands.
  - Pulls down enemies lifted by Sigma's Gravitic Flux and Wrecking Ball during Piledriver, but does not prevent their effects.
  - Ravenous Vortex does not affect Petal Platform.

#### Nemesis Form
- **Key**: LSHIFT
- **Cooldown**: 8 seconds
- **Type**: Ability
- **Effect**: Transform into Nemesis Form, changing your attacks and gaining bonus armor.
- **Armor**: 275
- **Cast time**: 0 + 0.5 seconds
- **Duration**: 8 seconds
- **Mov. speed buff**: +20%
- **Keywords**: armor, reloads, speed cap, transformation
- **Additional details**:
  - Grants Ramattra armor and movement speed and replaces Void Accelerator and Void Barrier with Pummel and Block.
  - Cooldown starts when the transformation ends.
  - Nemesis Form is not interrupted by crowd control.
  - Ramattra can still use regular Quick Melee while in Nemesis Form.
  - Nemesis Form's movement speed buff does not count towards global movement speed buff cap.
- **6v6 details**:
  - Bonus armor reduced from 275 to 225.

#### Block
- **Key**: RMB (Nemesis Form)
- **Cooldown**: 1 second
- **Type**: Ability (Nemesis Form)
- **Effect**: Significantly reduces damage taken from the front and reduces movement speed.
- **Dmg. reduction**: -75% taken
- **Cast time**: 0 + 0.3 seconds
- **Duration**: 0.2 seconds (min)
- **View angle**: 106.3 degrees (horizontal)
- **Mov. speed penalty**: -50%
- **Keywords**: channeled
- **Additional details**:
  - Exclusive to Nemesis form.
  - Cooldown starts when blocking is stopped.
  - No maximum duration; only limited by the duration of Nemesis Form.
  - Block is a channeled ability; the ability is interrupted when Ramattra is affected by stunned, knocked down or hacked, including subsidiary effects.
  - The impact damage from the instance that applied the effect will still be blocked.
  - Damage is blocked if the horizontal angle between the direction Ramattra is facing and the direction from the impact location to its source is less than 53.15 degrees.
  - Ramattra's vertical view angle does not affect blocking.
  - Effectiveness extends to area abilities and splash damage from projectiles.
  - Damage is generally blocked when facing the center of the AoE.
  - Damage from Graviton Surge and Ravenous Vortex is blocked by facing the hero that used it instead of the AoE center.
  - Damage from Dragonstrike and Molten Core is blocked regardless of facing direction.
  - Does not reduce damage from Sombra's EMP or Sigma's Gravitic Flux (incl. both lift and slam).
  - Block mitigates delayed or triggered detonation damage from stuck projectiles and debuffs, regardless of the direction Ramattra is facing.
  - Hides head hitbox from the front.
  - Block overrides the global 50% damage reduction buff cap.

### Ultimate Ability

#### Annihilation
- **Key**: Q
- **Cost**: 2300 points
- **Type**: Ultimate Ability
- **Effect Type**: Area of effect Beam
- **Effect**: Enter Nemesis Form and create a deadly swarm that lashes out at nearby enemies, persisting longer when damaging enemies.
- **Damage**: 35 per second
- **Headshot**: ✕
- **Cast time**: 0 + 0.5 seconds (Omnic form) / None (Nemesis form)
- **Duration**: 3 - 20 seconds
- **Radius**: 13 meters
- **Interactions**: Ignores barriers, Ignores Defense Matrix/Kinetic Grasp, Ignores Deflect/Javelin Spin, Ignores damage boosts, Ignores Amplification Matrix
- **Keywords**: area of effect, beam, reloads, transformation
- **Additional details**:
  - Transforms into Nemesis form until the Ultimate ends.
  - If Annihilation is activated from Nemesis Form, it has no recovery time and Ramattra regains the armor bonus from entering Nemesis Form.
  - The cooldown of Nemesis Form is not affected by Annihilation.
  - If Annihilation is activated from Nemesis Form, Nemesis Form's cooldown immediately begins as Annihilation is activated.
  - Making it possible to chain Nemesis Form into Annihilation into another Nemesis Form if Annihilation lasts longer than the cooldown of Nemesis Form.
  - Annihilation's tether damage by energy swarm is not interrupted by crowd control.
  - Timer ticks down at 85% reduced rate when any enemy Heroes are affected by Annihilation, resulting in a maximum duration of 20 seconds.
  - Enemies must be within line of sight to be affected by Annihilation.
  - Does not affect enemies through barriers, including Zarya's Particle Barrier and Projected Barrier, or terrain-like objects, like Mei's Ice Wall.
  - Does not affect invulnerable enemies, like Zenyatta during Transcendence.
  - B.O.B. counts as a valid target.
  - Constructs, such as Symmetra's Sentry Turrets and Torbjorn's Deploy Turret, do not take damage.
  - Does not affect Sombra while she is invisible, unless Ramattra enters her detection radius.
  - Can be canceled by (re)activating Nemesis Form ability.

## Perks

### Minor Perks

A Minor Perk is unlocked at level 2.

#### Relentless Form
- **Type**: Minor Perk
- **Effect**: While Nemesis Form is active, eliminations extend the duration by 2 seconds. Half duration gained during Annihilation.

#### Prolonged Barrier
- **Type**: Minor Perk
- **Effect**: Void Barrier's duration and size is increased by 25%.
- **Duration**: 5 seconds
- **Additional details**:
  - Removed in Season 18, re-added in Reign of Talon Season 2: Summit.

### Major Perks

A Major Perk is unlocked at level 3.

#### Nanite Repair
- **Type**: Major Perk
- **Effect**: Ramattra is healed for 75 health per second while within Ravenous Vortex.
- **Healing**: 75 per second

#### Void Surge
- **Type**: Major Perk
- **Effect Type**: Shotgun (projectile)
- **Effect**: Void Accelerator periodically releases a burst of 6 additional projectiles during continuous fire.
- **Damage**: 5 (per pellet) / 30 (per burst)
- **Headshot**: ✓ (x2)
- **Shots per volley**: 6
- **Projectile radius**: 0.15 meters
- **Spread**: 2.2 degrees
- **Interactions**: Ignores barriers, Ignores Defense Matrix/Kinetic Grasp, Ignores Deflect/Javelin Spin, Ignores damage boosts, Ignores Amplification Matrix
- **Keywords**: critical, travel time
- **Additional details**:
  - Damage per second: 175 (140 overall w/ reload)
  - Activates every 15 shots.
  - Increases damage from a full clip of ammo from 500 to 700.

#### Vengeful Vortex
- **Type**: Major Perk
- **Effect**: While Ravenous Vortex is airborne, use E again to detonate it, dealing 50 damage and pulling enemies downward.
- **Damage**: 50
- **Headshot**: ✕
- **Radius**: 6 meters
- **Additional details**:
  - Integrated into base kit in Reign of Talon Season 2.
  - Once detonated, the projectile falls straight down and creates a vortex at the location where it landed.
  - Automatically detonates upon hitting the ground if the projectile has travelled at least 4 meters.
