# Deployables（可部署物）

**Deployables（可部署物）** are entities produced by hero（英雄） abilities（技能） that, once deployed in a location, stay in the map until destroyed or expired. Most deployables do not count as heroes for the purpose of most game mechanics and are unaffected by most status effects（状态效果）. Any damage or healing dealt to deployables does not grant ultimate charge（终极技能充能）. All Barriers（屏障） are considered deployables.
In the advanced information panel, deployables are marked with the following keyword and description:
- **deployable（可部署物）**: A non-player entity with a unique health pool（独立生命值池）.

## Details（详情）

Some deployables can be hacked（黑客入侵） by Sombra, either disabling or destroying them. Her [Hack](/wiki/Sombra#Hack) can only interact with a select few deployables, whilst her [EMP](/wiki/Sombra#EMP) can interact differently and affects most deployables. Indestructible deployables, such as [Amplification Matrix](/wiki/Baptiste#Amplification_Matrix) and [Blizzard](/wiki/Mei#Blizzard), are completely destroyed by her [EMP](/wiki/Sombra#EMP), as well as any [Barriers](/wiki/Barriers) (which are deployables). [Tree of Life](/wiki/Lifeweaver#Tree_of_Life) still takes damage, but is not directly destroyed or negated by EMP. Other deployables completey ingore EMP and Hack, such as [Ice Wall](/wiki/Mei#Ice_Wall) and [Hyper Ring](/wiki/Juno#Hyper_Ring).
Some deployables can be affected by Burning（灼烧）, depending on the deployable and source of burning. For example, [Barriers](/wiki/Barrier) cannot be ignited by [Anran](/wiki/Anran)'s [Ignition](/wiki/Anran#Ignition) or [Mauga](/wiki/Mauga)'s [Incendiary Chaingun](/wiki/Mauga#Incendiary_Chaingun), but can be ignited by [Ashe](/wiki/Ashe)'s [Dynamite](/wiki/Ashe#Dynamite).
Deployables can either be deployed directly or as a projectile（弹道）.

### Directly Deployed（直接部署）

Deployables that are directly deployed can be either instant or require verification. When instant, they will be deployed immediately upon using the ability, which is the case of most [Barriers](/wiki/Barrier) such as [Reinhardt](/wiki/Reinhardt)'s [Barrier Field](/wiki/Reinhardt#Barrier_Field), [Brigitte](/wiki/Brigitte)'s [Barrier Shield](/wiki/Brigitte#Barrier_Shield) and [Zarya](/wiki/Zarya)'s [Particle Barrier](/wiki/Zarya#Particle_Barrier) and [Projected Barrier](/wiki/Zarya#Projected_Barrier), as well as with non-barriers such as [Ashe](/wiki/Ashe)'s [B.O.B.](/wiki/Ashe#B.O.B.) and [Mei](/wiki/Mei)'s [Ice Wall](/wiki/Mei#Ice_Wall).
Alternatively, they may require verification before deployment, that allow the player to choose where in the environment to place it, such as with [Symmetra](/wiki/Symmetra)'s [Photon Barrier](/wiki/Symmetra#Photon_Barrier), [Lifeweaver](/wiki/Lifeweaver)'s [Tree of Life](/wiki/Lifeweaver#Tree_of_Life) and [Mizuki](/wiki/Mizuki)'s [Kekkai Sanctuary](/wiki/Mizuki#Kekkai_Sanctuary). Typically, the horizontal orientation of the ability can be changed when verifying the placement.

### Projectile Deployed（弹道部署）

Deployables can also be deployed via a projectile. The type of projectile depends on the ability and its counters varies heavily.
Most deployables deployed this way are from a STRONG PROJECTILE, meaning they cannot be negated by abilities such as [Defense Matrix](/wiki/D.Va#Defense_Matrix) or [Kinetic Grasp](/wiki/Sigma#Kinetic_Grasp). This applies to a variety of deployables, such as [Torbjörn](/wiki/Torbj%C3%B6rn)'s [Deploy Turret](/wiki/Torbj%C3%B6rn#Deploy_Turret), [Symmetra](/wiki/Symmetra)'s [Sentry Turret](/wiki/Symmetra#Sentry_Turret), [Wrecking Ball](/wiki/Wrecking_Ball)'s [Minefield](/wiki/Wrecking_Ball#Minefield) and [Juno](/wiki/Juno)'s [Hyper Ring](/wiki/Juno#Hyper_Ring).
Similarly, some abilities of the projectile-made deployables feature the IGNORE BARRIER（无视屏障） keyword, meaning they will ignore barriers and heroes during deployment.
The damage from these deployables can, in rare instances, be amplified if the projectile passes through [Amplification Matrix](/wiki/Baptiste#Amplification_Matrix), such as with [Mei](/wiki/Mei)'s [Blizzard](/wiki/Mei#Blizzard) and [Junkrat](/wiki/Junkrat)'s [Concussion Mine](/wiki/Junkrat#Concussion_Mine), but this is not the standard amongst deployables.

## List of Deployables（可部署物列表）

### Standard（标准）

Most deployables have collision with heroes and can block projectiles（弹道）. They will not block line of sight（视线） for area of effect（范围效果） abilities, however.
These are clear, destructible deployables with unique health pools（独立生命值池） separate from the hero. They are not linked to the hero position and, after deployment, apply some sort of damage, healing, effect, or trigger when an enemy interacts with them.

| 英雄（Hero） | 物件（Object） | 技能类型（Ability Type） | 冷却时间（Cooldown） | 终极技能消耗（Ultimate Cost） | 生命值（Health） | 护盾（Shields） | 持续时间（Duration） | 可入侵（Hackable） | 详情（Details） |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [Baptiste](/wiki/Baptiste) | [Immortality Field](/wiki/Baptiste#Immortality_Field) | 技能（Ability） | 22 seconds |  | 125 |  | 5 seconds (generator) 5.5 seconds (field) | Yes (destroyed) | Can be destroyed by Tree of Life. Effect lasts 0.5 s after destroyed or hacked. |
| [Illari](/wiki/Illari) | [Healing Pylon](/wiki/Illari#Healing_Pylon) | 技能（Ability） | 7 seconds (default) 14 seconds (under attack) |  | 75 | 50 | Until destroyed 1.3 seconds (build time) | Yes (disabled) | Can be destroyed by B.O.B. (while charging) or the Tree of Life. Can be "frozen" if the pylon touches Ice Wall or stays within Blizzard. Can be manually replaced by player. Can be manually destroyed by player. Can be "stunned" by stunning movement abilities, like Charge or Shield Bash (during Rally). |
| [Junkrat](/wiki/Junkrat) | [Concussion Mine](/wiki/Junkrat#Concussion_Mine) | 技能（Ability） | 8 seconds, 2 charges |  | 25 |  | Until detonated or replaced | No | Can be manually replaced by player. Can be destroyed by Tree of Life. Has no collision. Can be destroyed by Defense Matrix, Kinetic Grasp or Javelin Spin and reflected by Deflect. |
| [Junkrat](/wiki/Junkrat) | [Steel Trap](/wiki/Junkrat#Steel_Trap) | 技能（Ability） | 10 seconds |  | 100 |  | Until triggered or replaced (trap) 2.5 seconds (root) | No | Can be manually replaced by player. Can be destroyed by Tree of Life. Has no collision. |
| [Sierra](/wiki/Sierra) | [Anchor Drone](/wiki/Sierra#Anchor_Drone) | 技能（Ability） | 11 seconds |  | 125 |  | 9 seconds | Yes (destroyed) | Can be destroyed by Tree of Life. |
| [Symmetra](/wiki/Symmetra) | [Sentry Turret](/wiki/Symmetra#Sentry_Turret) | 技能（Ability） | 10 seconds, 3 charges |  | 40 |  | Until destroyed or replaced | [EMP](/wiki/Sombra#EMP) only (disabled) | Can be manually replaced by player. Can be destroyed by Tree of Life. Has no collision. |
| [Symmetra](/wiki/Symmetra) | [Teleporter](/wiki/Symmetra#Teleporter) | 技能（Ability） | 12 seconds |  | 100 | 200 | 10 seconds | [EMP](/wiki/Sombra#EMP) only (disabled) | Can be destroyed by Tree of Life. Has no collision. |
| [Torbjörn](/wiki/Torbj%C3%B6rn) | [Deploy Turret](/wiki/Torbj%C3%B6rn#Deploy_Turret) | 技能（Ability） | 5 seconds (default) 12 seconds (in combat) |  | 225 |  | Until destroyed or replaced | Yes (disabled) | Can be manually replaced by player. Can be manually destroyed by player. Can be destroyed by Tree of Life. |
| [Widowmaker](/wiki/Widowmaker) | [Venom Mine](/wiki/Widowmaker#Venom_Mine) | 技能（Ability） | 15 seconds |  | 1 |  | Until replaced or destroyed (mine) 1.4 seconds (arming time) 5 seconds (poison) | No | Can be manually replaced by player. Can be destroyed by Tree of Life. |
| [Wrecking Ball](/wiki/Wrecking_Ball) | [Minefield](/wiki/Wrecking_Ball#Minefield) | 终极技能（Ultimate Ability） |  | 1850 points | 60 |  | 16 seconds (on ground) 1.25 seconds (arming time) | [EMP](/wiki/Sombra#EMP) only (disabled) |  |

### Barriers（屏障）

*Main article: [Barrier（屏障）](/wiki/Barrier)*
Barriers（屏障） are semi-transparent, semi-permeable deployables that block most types of incoming damage, but do not prevent heroes from crossing. Barriers only affect the opposing team. Some attacks, including all melee attacks pierce barriers. Barriers can also block line of sight（视线） for most area of effect（范围效果） and targeted abilities. All barriers can be destroyed by Sombra's [EMP](/wiki/Sombra#EMP).
Every barrier in the game is a DEPLOYABLE, with the sole exception of [Domina](/wiki/Domina)'s [Panopticon](/wiki/Domina#Panopticon), which is still considered a [Barrier](/wiki/Barrier).
In the advanced information panel, barriers are marked with the following keyword and description:
- **barrier（屏障）**: A physical construct with health that absorbs most ranged attacks and abilities but does not block hero movement. Pierced by Melee（近战）.

| 英雄（Hero） | 物件（Object） | 技能类型（Ability Type） | 冷却时间（Cooldown） | 终极技能消耗（Ultimate Cost） | 屏障生命值（Barrier health） | 持续时间（Duration） | 可入侵（Hackable） | 详情（Details） |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [Brigitte](/wiki/Brigitte) | [Barrier Shield](/wiki/Brigitte#Barrier_Shield) | 技能（Ability） | 5 seconds (destroyed) |  | 300 (default) 750 (during Rally) |  | [EMP](/wiki/Sombra#EMP) only (destroyed) | Is attached to the hero and will move with them. |
| [Domina](/wiki/Domina) | [Barrier Array](/wiki/Domina#Barrier_Array) | 技能（Ability） | 14 seconds |  | 225 (per barrier segment) | 8 seconds | [EMP](/wiki/Sombra#EMP) only (destroyed) | Is stationed wherever it's placed, even after moving/temporary platforms move away or expire. |
| [Mauga](/wiki/Mauga) | [Cage Fight](/wiki/Mauga#Cage_Fight) | 终极技能（Ultimate Ability） |  | 2700 points | 1200 | 8 seconds | [EMP](/wiki/Sombra#EMP) only (destroyed) |  |
| [Orisa](/wiki/Orisa) | [Protective Barrier](/wiki/Orisa#Protective_Barrier) | 大天赋（Major Perk） | 8 seconds |  | 600 | 6 seconds | [EMP](/wiki/Sombra#EMP) only (destroyed) | Perk only. |
| [Ramattra](/wiki/Ramattra) | [Void Barrier](/wiki/Ramattra#Void_Barrier) | 技能（Ability，Omnic Form） | 12 seconds |  | 1000 | 4 seconds | [EMP](/wiki/Sombra#EMP) only (destroyed) | Exclusive to Omnic for, however returned in Season 15 with major perk.. Is stationed wherever it's placed, even after moving/temporary platforms move away or expire. Increase size and duration with Prolonged Barrier perk. |
| [Reinhardt](/wiki/Reinhardt) | [Barrier Field](/wiki/Reinhardt#Barrier_Field) | 技能（Ability） | 5 seconds (destroyed) |  | 1500 |  | [EMP](/wiki/Sombra#EMP) only (destroyed) | Is attached to the hero and will move with them. 1800 health in 6v6. |
| [Sigma](/wiki/Sigma) | [Experimental Barrier](/wiki/Sigma#Experimental_Barrier) | 技能（Ability） | 1 second (recalled) 5 seconds (destroyed) |  | 650 | Until recalled or destroyed | Yes (when Sigma is hacked) | Can be recalled by player. Regenerates when inactive. Destroyed by EMP. Automatically retracted if Sigma himself is Hacked. Automatically stop moving when it touch the object. 600 health in 6v6. |
| [Symmetra](/wiki/Symmetra) | [Photon Barrier](/wiki/Symmetra#Photon_Barrier) | 终极技能（Ultimate Ability） |  | 2025 points | 4000 | 12 seconds | [EMP](/wiki/Sombra#EMP) only (destroyed) |  |
| [Symmetra](/wiki/Symmetra) | [Hovering Barrier](/wiki/Symmetra#Hovering_Barrier) | 大天赋（Major Perk） | 12 seconds |  | 600 | 6 seconds | [EMP](/wiki/Sombra#EMP) only (destroyed) | Perk only. Immediately destroyed when it touch the wall. |
| [Winston](/wiki/Winston) | [Barrier Projector](/wiki/Winston#Barrier_Projector) | 技能（Ability） | 12 seconds |  | 650 | 8 seconds | [EMP](/wiki/Sombra#EMP) only (destroyed) |  |
| [Wrecking Ball](/wiki/Wrecking_Ball) | [Adaptive Barrier](/wiki/Wrecking_Ball#Adaptive_Barrier) | 大天赋（Major Perk） |  |  | 150 | 1.5 seconds | [EMP](/wiki/Sombra#EMP) only (destroyed) | Perk only. Is attached to the hero and will move with them. |
| [Zarya](/wiki/Zarya) | [Particle Barrier](/wiki/Zarya#Particle_Barrier) | 技能（Ability） | 11 seconds, 2 charges |  | 225 | 2.25 seconds | [EMP](/wiki/Sombra#EMP) only (destroyed, gain [Energy](/wiki/Zarya#Energy) ) | Is attached to the hero and will move with them. 200 health in 6v6. |
| [Zarya](/wiki/Zarya) | [Projected Barrier](/wiki/Zarya#Projected_Barrier) | 技能（Ability） | 9 seconds, 2 charges |  |  | 2.25 seconds | [EMP](/wiki/Sombra#EMP) only (destroyed, gain [Energy](/wiki/Zarya#Energy)) | Is attached to the target hero and will move with them. 200 health in 6v6. |

### Terrain-Like（类地形）

Terrain-like deployables interact with most abilities as if they were terrain. For example, other deployables can be deployed on them, and abilities like [Grappling Claw](/wiki/Wrecking_Ball#Grappling_Claw) can attach to them. They can block line of sight（视线） for area of effect（范围效果） abilities, including most effects that would pierce barriers.

| 英雄（Hero） | 物件（Object） | 技能类型（Ability Type） | 冷却时间（Cooldown） | 终极技能消耗（Ultimate Cost） | 生命值（Health） | 持续时间（Duration） | 可入侵（Hackable） | 详情（Details） |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [Hazard](/wiki/Hazard) | [Jagged Wall](/wiki/Hazard#Jagged_Wall) | 技能（Ability） | 12 seconds |  | 400 | 10 seconds (projectile) 0.5 seconds (wall, min) 6 seconds (wall, max) | No | Has a walkable top surface. Can be manually destroyed by player. Cannot be destroyed by Tree of Life. Tree can be placed on its top surface and the wall can attach to the tree. |
| [Lifeweaver](/wiki/Lifeweaver) | [Petal Platform](/wiki/Lifeweaver#Petal_Platform) | 技能（Ability） | 12 seconds |  | 300 | ∞ (unused) 12 seconds (raised total) | Yes (disabled if on ground, destroyed if activated) | Has a walkable top surface. Can be manually destroyed or replaced by player. Cannot be destroyed by Tree of Life. Tree can be placed on its top surface and moved by the platform. |
| [Lifeweaver](/wiki/Lifeweaver) | [Tree of Life](/wiki/Lifeweaver#Tree_of_Life) | 终极技能（Ultimate Ability） |  | 2400 points | 1200 | 15 seconds (tree) 6 seconds (overhealth) | No | Can be manually destroyed by player. Destroys most other deployables when it falls on top of them or is deployed at their location. |
| [Mei](/wiki/Mei) | [Ice Wall](/wiki/Mei#Ice_Wall) | 技能（Ability） | 12 seconds |  | 250 per pillar 5 pillars | Up to 5 seconds 0.5 seconds recovery | No | Has a walkable top surface. Can be manually destroyed by player. Pillars can be destroyed or blocked by Tree of Life. |
| [Mei](/wiki/Mei) | [Glacial Propulsion](/wiki/Mei#Glacial_Propulsion) | 小天赋（Minor Perk） | 10 seconds |  |  |  | No | Automatically destroyed sooner. |

### Invulnerable（无敌）

These deployables have no unique Hit points（生命值） and as such, cannot be damaged. They have no collision and mostly cannot be interacted with.
In the advanced information panel, deployables are marked with the following keyword and description:
- **deployable✱（不可摧毁的可部署物）**: This Deployable cannot be damaged.

| 英雄（Hero） | 物件（Object） | 技能类型（Ability Type） | 冷却时间（Cooldown） | 终极技能消耗（Ultimate Cost） | 持续时间（Duration） | 可入侵（Hackable） | 详情（Details） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [Baptiste](/wiki/Baptiste) | [Amplification Matrix](/wiki/Baptiste#Amplification_Matrix) | 终极技能（Ultimate Ability） |  | 2550 points | 10 seconds | [EMP](/wiki/Sombra#EMP) only (destroyed) |  |
| [D.Va](/wiki/D.Va) | [Self-Destruct](/wiki/D.Va#Self-Destruct) | 终极技能（Ultimate Ability，Mech） |  | 1700 points | 3 seconds | No |  |
| [Juno](/wiki/Juno) | [Hyper Ring](/wiki/Juno#Hyper_Ring) | 技能（Ability） | 14 seconds |  | 6 seconds (ring) 3 seconds (speed boost) | No |  |
| [Kiriko](/wiki/Kiriko) | [Kitsune Rush](/wiki/Kiriko#Kitsune_Rush) | 终极技能（Ultimate Ability） |  | 2725 points | 8 seconds (area) 1 second (lingering buff) | No |  |
| [Mei](/wiki/Mei) | [Blizzard](/wiki/Mei#Blizzard) | 终极技能（Ultimate Ability） |  | 1925 points | 4.25 seconds | [EMP](/wiki/Sombra#EMP) only (destroyed) |  |
| [Mizuki](/wiki/Mizuki) | [Kekkai Sanctuary](/wiki/Mizuki#Kekkai_Sanctuary) | 终极技能（Ultimate Ability） |  | 3100 points | 6 seconds 0.3 seconds (linger) | No |  |
| [Soldier: 76](/wiki/Soldier:_76) | [Biotic Field](/wiki/Soldier:_76#Biotic_Field) | 技能（Ability） | 15 seconds |  | 5 seconds | No |  |

### Other（其他）

These deployables are unique to others, interacting or acting very differently to how other deployables typically do.

| 英雄（Hero） | 物件（Object） | 技能类型（Ability Type） | 冷却时间（Cooldown） | 终极技能消耗（Ultimate Cost） | 持续时间（Duration） | 可入侵（Hackable） | 详情（Details） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [Ashe](/wiki/Ashe) | [B.O.B.](/wiki/Ashe#B.O.B.) | 终极技能（Ultimate Ability） |  | 2450 points | 1.5 seconds (immobilize base) 0.5 seconds (immobilize flying) 4 seconds (charging) 10 seconds (after stopping) | Yes (temporarily disabled) | Acts more an additional hero rather than deployable and can contest objectives. Can be healed and interacted with by abilities and effects that target players. |
| [Junkrat](/wiki/Junkrat) | [RIP-Tire](/wiki/Junkrat#RIP-Tire) | 终极技能（Ultimate Ability） |  | 2100 points | 10 seconds (max) | No | Player perspective and movement if shifted to the deployable, which they control. |

### Removed（已移除）

These deployables have been removed from the game.

| 英雄（Hero） | 物件（Object） | 技能类型（Ability Type） | 冷却时间（Cooldown） | 终极技能消耗（Ultimate Cost） | 生命值（Health） | 护盾（Shields） | 屏障生命值（Barrier health） | 持续时间（Duration） | 可入侵（Hackable） | 备注（Notes） |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [Orisa](/wiki/Orisa) | [Supercharger](/wiki/Orisa#Supercharger) | 终极技能（Ultimate Ability） |  | 1680 points | 200 |  |  | 15 seconds | Yes (disabled) | Removed in Overwatch 2. |
| [Roadhog](/wiki/Roadhog) | [Pig Pen](/wiki/Roadhog#Pig_Pen) | 技能（Ability） | 12 seconds |  | 100 |  |  | 0.8 seconds (arming delay) 3 seconds (slow) | No | Removed in Overwatch 2 Season 18. |
| [Sombra](/wiki/Sombra) | [Translocator (old)](/wiki/Sombra#Translocator_(old)) | 技能（Ability） | 6 seconds |  | 5 |  |  | ∞ | No | Reworked in Season 7 of Overwatch 2. Can be manually destroyed by player. Can be destroyed by Tree of Life. Has no collision. |
| [Symmetra](/wiki/Symmetra) | [Photon Barrier (old)](/wiki/Symmetra#Photon_Barrier_(old)) | 技能（Ability） | 10 seconds |  |  |  | 1000 | Until impact | [EMP](/wiki/Sombra#EMP) only (destroyed) |  |
| [Symmetra](/wiki/Symmetra) | [Teleporter (old)](/wiki/Symmetra#Teleporter_(old)) | 终极技能（Ultimate Ability） |  | 1000 points | 50 | 350 |  | Until destroyed or out of uses | [EMP](/wiki/Sombra#EMP) only (destroyed) | Can be manually replaced by teammates. |
| [Symmetra](/wiki/Symmetra) | [Shield Generator](/wiki/Symmetra#Shield_Generator) | 终极技能（Ultimate Ability） |  | 1000 points | 50 | 350 (teleporter) +75 (to allies) |  | 5 seconds fade delay Until destroyed (Generator) | [EMP](/wiki/Sombra#EMP) only (destroyed) | Can be manually replaced by teammates. |