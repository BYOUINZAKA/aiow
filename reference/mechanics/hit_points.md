# Hit points（生命值）

**Hit points（生命值，简称 HP）** represent how much damage a hero（英雄） or object（物体/物件） can take. The current and total hit points of the unit are shown in their health bar, divided into bars each worth 25 HP.

## Overview（概述）

There are 4 main types of hit points in Overwatch. From bottom to top these are [health](#health)（生命）, [armor](#armor)（护甲）, [shields](#shields)（护盾）, and [overhealth](#overhealth)（额外生命/过量生命）. Out of the four, health, armor and shields are *recoverable HP（可恢复生命值）*, meaning that they can be restored by [healing（治疗）](/wiki/Healing), whereas overhealth is *non-recoverable HP（不可恢复生命值）*. When taking damage, hit points will be consumed in order from top to bottom, and when being healed, restored from bottom to top.

Each type of hit points has certain properties, which only apply to that portion of HP. For example, if an instance of damage is higher than remaining armor, the damage reduction will only apply in proportion to the amount of damage the armor would take, and shields will only regenerate itself rather than the other types of hit points above or below them.

A hero's HP is "low" at 50% and "critical" at 25%. Their location will be shown to all friendly heroes. If a hero's HP becomes ~25-30% or lower, a gasp sound effect is played and blood appears around the borders of the screen (no blood in Junkenstein modes and tutorial), with the exception of 175 HP heroes, who get it at 70 HP (currently only [Tracer](/wiki/Tracer) and [pilot D.Va](/wiki/Eject!)).

All heroes have an out-of-combat health regeneration passive: they will start to self-heal after not taking damage for 6 seconds, at a rate of 10 health per second + 5% of max health per second. This affects all hit point types equally, and stacks with shield regeneration.

## Health（生命）

The most basic form of HP is **health（生命）**, which appears on all heroes. It is the bottom-most type of HP, which is depleted when there is no armor or shields to protect it, and is the first to be replenished when being healed. If a hero's health comes to 0, they will die. Heroes in the [Tank role（坦克职责）](/wiki/Roles) have an additional 150 Health in 5v5 Role Queue game modes. Health is colored **white**.

## Armor（护甲）

**Armor（护甲）** is a type of recoverable HP that reduces damage by 7, up to a maximum of 50%, and reduces beam damage by 30%, to that portion of health. Armor hit points are applied on top of health and below shields. The following heroes have armor as part of their baseline health pool: [D.Va](/wiki/D.Va), [Hazard](/wiki/Hazard), [Mauga](/wiki/Mauga), [Orisa](/wiki/Orisa), [Ramattra](/wiki/Ramattra), [Reinhardt](/wiki/Reinhardt), [Winston](/wiki/Winston), [Wrecking Ball](/wiki/Wrecking_Ball), [Bastion](/wiki/Bastion), [Torbjörn](/wiki/Torbj%C3%B6rn), [Vendetta](/wiki/Vendetta) and [Brigitte](/wiki/Brigitte). Armor can also be obtained through some abilities. Armor is colored **orange**.

Armor is extremely effective against attacks that consist of multiple smaller instances of damage, like shotguns. For every instance of damage received - that is not from a [beam（光束/射线）](/wiki/Beam) or a [damage over time（持续伤害，DoT）](/wiki/Damage_over_time) effect - armor reduces the damage received by 7, up to a maximum of 50% of the incoming damage. In other words, any damage instance that is lower than 14, will be halved instead of being reduced by flat 7 damage. Direct hit bonuses from explosive projectiles are dealt in the same instance as the splash damage, meaning that armor reduction only applies once. However, for shotgun and burst weapons, each pellet is a separate damage instance, so armor reduction is applied for each projectile. Armor reduction is always applied in full if the damage instance removes any armored health - either upon transitioning from shields or over health to armor or from armor to base health.

Against beams and damage-over-time effects, armor works differently: armor reduces the damage of beam-type weapons by 30%, regardless of the amount of damage dealt by instance, and damage over time effects are completely exempt from the reduction. Exceptionally, Winston's [Tesla Cannon（特斯拉炮）](/wiki/Winston#Tesla_Cannon) also pierces the damage reduction from armor, causing it to deal the same damage to armor as it would to normal health.

Armor is applied after all other [damage modifications（伤害调整）](/wiki/Damage_modification), however the combined reduction of armor and other modifications to damage taken may not exceed 50%, unless a single ability increases it past that point. For example, if Bastion were to take 100 damage while transformed, his [Ironclad（铁甲）](/wiki/Bastion#Ironclad) passive (-20% taken) would reduce it to 80, and then armor would further reduce it by 7. This does not hit the 50% reduction limit, so it results in Bastion taking 73 damage. On the other hand, if a fortified Orisa (that has depleted their overhealth) would take 100 damage, [Fortify（强固）](/wiki/Orisa#Fortify) (-45% taken) reduces it to 55, and armor would then reduce it by another 7 points to 48 damage. But because this is equivalent to a 52% total reduction, the reduction is limited to 50% and Orisa takes 50 damage.

In the advanced information panel, armor is marked with the following keyword and description:

> **armor**: Health that reduces damage by 7 if greater than or equal to 14. Reduces damage below 14 by 50%. Reduces Beam damage by 30%.

## Shields（护盾）

**Shields（护盾）** are a type of recoverable HP that automatically regenerate while not taking damage. Shield is the topmost form of recoverable hit points, above armor. The following heroes have shields as part of their baseline health pool: [Domina](/wiki/Domina), [Sigma](/wiki/Sigma), [Wrecking Ball](/wiki/Wrecking_Ball), [Zarya](/wiki/Zarya), [Symmetra](/wiki/Symmetra), [Juno](/wiki/Juno), [Echo](/wiki/Echo), [Lifeweaver](/wiki/Lifeweaver) and [Zenyatta](/wiki/Zenyatta). [D.Va](/wiki/D.Va) and [Pharah](/wiki/Pharah) also convert some of their normal health into shields through certain [perks（天赋/专长）](/wiki/Perks). Some [objects（物体/物件）](/wiki/Objects) also have shield HP. Shields are colored **light blue**.

After not taking damage for 3 seconds, shields start regenerating at a rate of 30 shields per second. This recovery is treated as a form of healing, meaning that it can be amplified by certain effects or blocked by [anti-heal（禁疗）](/wiki/Crowd_Control#Anti-Heal). The shield regeneration works additively to the passive regen all heroes have, allowing a hero to heal up to 40 + 5% of their max HP per second without assistance, given they have shield health to regen.

In the advanced information panel, shield is marked with the following keyword and description:

> **shield**: Health that regenerates 30 per second after not taking damage for 3 seconds.

### Barrier health（屏障生命值）

[Barrier（屏障）](/wiki/Barrier) health is a type of shield health. The main difference between barrier health and regular shields is their regeneration: Barrier health only regenerates while the barrier is inactive, meaning only recallable barriers can regenerate. Furthermore, the delay before regeneration is 2 seconds instead of 3, and the regeneration rate varies between barriers. Barriers are also destroyed by Sombra's [EMP（电磁脉冲）](/wiki/Sombra#EMP) if they are hit while active, unlike shields.

In the advanced information panel, barrier is marked with the following keyword and description:

> **barrier**: A physical construct with health that absorbs most ranged attacks and abilities but does not block hero movement. Pierced by Melee.

## Overhealth（额外生命）

**Overhealth（额外生命/过量生命）** is a type of non-recoverable HP that represents most temporary forms of HP in Overwatch 2. It is only gained through abilities. Overhealth can decay either over time or immediately at the end of a timer. Enemies receive 50% less [ultimate charge（终极技能充能）](/wiki/Ultimate_charge) and [perk（天赋/专长）](/wiki/Perk) progress from damage dealt to overhealth. Overhealth is represented by a **green** health bar.

In the advanced information panel, overhealth is marked with the following keyword and description:

> **overhealth**: This ability gives additional health that cannot be healed and gives enemies 50% less ultimate charge when damaged.

## Temporary Armor & Shields（临时护甲与护盾）

Temporary armor & shields were a prominent feature used in [Overwatch](/wiki/Overwatch). They are types of non-recoverable HP similar to Overhealth. Temporary armor (colored *dark orange*) granted the same effects as regular armor. Temporary shields (colored *dark blue*) granted no unique effects. In [Overwatch 2](/wiki/Overwatch_2), all abilities at the time that provided temporary armor & shields were removed to help reduce visual noise when multiple types of hit points were applied to a hero, especially in [Hero Missions](/wiki/Hero_Missions) and [Story Missions](/wiki/Story_Missions). All abilities that previously granted temporary armor or shields in [Overwatch](/wiki/Overwatch) were updated to grant overhealth in [Overwatch 2](/wiki/Overwatch_2).

Temporary armor & shields can still be accessed through [Workshop（地图工坊）](/wiki/Workshop) actions, where they can be applied to a player with the *Add Health Pool to Player* action. While temporary armor is still dark orange, temporary shields are now yellow instead of the dark blue in [Overwatch](/wiki/Overwatch). Despite this, they both maintain the same functionality they had in [Overwatch](/wiki/Overwatch).

In [Overwatch 2](/wiki/Overwatch_2), they reintroduced aspects of temporary armor with the release of [Ramattra](/wiki/Ramattra). His [Nemesis Form（天罚形态）](/wiki/Nemesis_Form) grants him additional armor health, which while healable in Nemesis Form, will disappear once the cooldown ends. As for temporary shields, aspects of this was reintroduced with [Venture](/wiki/Venture)'s kit, with their passive [Explorer's Resolve（探险家的决心）](/wiki/Explorer%27s_Resolve), which provided them with temporary shield health that regenerates (like regular shield health) but decay after a short while. Unlike [Overwatch](/wiki/Overwatch), both temporary armor and shields have the same color as regular armor and shields, being treated the same. Additionally, all abilities that grant temporary shields and armor in Overwatch 2 only grant them to the user, not allies.

## List of hero hit points（英雄生命值列表）

> *(This section was empty on the rendered page at the time of extraction.)*

## List of non-hero HP（非英雄单位生命值列表）

> *(This section was empty on the rendered page at the time of extraction.)*

## Trivia（花絮/小知识）

- If armor is hit, a metallic sound effect is played.
- If a hero's shields are destroyed, the screen becomes cracked.
- The bleed effect originally occurred when a hero's HP became 75 or lower. Since this was highly inefficient for Tanks, it was replaced with a more relativistic system.
- Hit points received an overhaul in Overwatch 2:
  - There used to be three types of non-recoverable HP: health, armor, and shields, which always goes on top of their respective recoverable counterparts.
  - Armor was changed to reduce all damage by 30%. This was reverted in Mid-Season 10.
  - Effectively, this meant that any attack that dealt more than ~16.67 damage were reduced more than before.
  - Prior to being reworked in Overwatch 2, Sombra's [EMP（电磁脉冲）](/wiki/Sombra#EMP) used to do massive bonus damage to shields, effectively destroying them upon hit.
- Armor originally treated the "ticks" of beams and damage-over-time effects as instances of damage. In general, beams and DoT tick once every 0.192 seconds (e.g. 50 DPS = 9.6 damage per 0.192 seconds). This means that most beams and DoT effects were reduced by ~26 DPS, and beams/DoT effects that did less than ~52 DPS were halved by armor. This was changed so that beams would always receive a 20% reduction against armor (later increased to 30%) and damage over time effects became unaffected by armor.
  - With the change to 30% reduction for beams, beams that did less than ~87 DPS were buffed against armor while beams that did more were nerfed.
  - Ana's [Biotic Rifle（生物步枪）](/wiki/Biotic_Rifle) inflicts a short DoT effect for its 70 damage, but the damage is unevenly split (2.24 + 6.72 + 26.88 + 26.88 + 7.28). As a result, it used to do 51.88 damage against armor (~30% reduction) before the changes.
- The priority order for damage was originally shields (non-recoverable, then recoverable), then armor (non-recoverable, then recoverable), and then health. This meant that the armor provided by [Rally（集结号令）](/wiki/Rally) would go underneath the shields of heroes such as [Zenyatta](/wiki/Zenyatta).
  - The Patch Notes for Patch 1.33.0.1, which issued this change, mentions "non-recoverable health" when listing the new priority order. Currently, non-recoverable health is only accessible through Workshop scripts, and is therefore inaccessible in standard play.
- [Symmetra](/wiki/Symmetra) originally had an ability called Photon Shield which allowed her to create 25 recoverable shields for her teammates. When Symmetra got her first rework, Photon Shield was removed and Shield Generator was added, which gave all surrounding teammates 75 recoverable shields. This too was removed upon Symmetra's second rework. Photon Shield and Shield Generator were the only ways heroes could have recoverable HP that were not found on their base HP.
- [B.O.B.](/wiki/Ashe#B.O.B.) is treated as an additional teammate, so he is affected by abilities that grant non-recoverable HP to allies, such as [Sound Barrier（音障）](/wiki/Sound_Barrier) and [Rally（集结号令）](/wiki/Rally). B.O.B. is the only non-hero that can have additional HP.
- The term "shields" is often informally used to refer to [barriers（屏障）](/wiki/Barrier). Since barriers have shields for their HP, anything that exclusively damages shields also damages barriers. Currently, the only ability that does that is [EMP（电磁脉冲）](/wiki/EMP); however, in the beta, Pharah's [Concussive Blast（震荡冲击）](/wiki/Concussive_Blast) used to be able to do 700 damage to shields and barriers.
- [Vendetta](/wiki/Vendetta)'s Sundering Blade will remove overhealth and ignore armor reduction.

## References（参考资料）

1. [Overwatch Beta Patch Notes – March 1, 2016](https://us.battle.net/forums/en/overwatch/topic/20742644653) — The health on Winston's barrier is specifically called "Shield health"
2. [OVERWATCH PTR PATCH NOTES – SEPTEMBER 21, 2018](https://us.forums.blizzard.com/en/overwatch/t/overwatch-ptr-patch-notes-september-21-2018/214168) — The health on Brigitte's barrier is specifically called "Shield health"
3. [March 19, 2019 Patch](/wiki/March_19,_2019_Patch)
4. [Overwatch Patch Notes – FEBRUARY 19, 2019](https://playoverwatch.com/en-us/news/patch-notes/pc/#patch-54983)
