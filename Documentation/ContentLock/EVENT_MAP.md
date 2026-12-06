# 冻结事件与转移

分支守卫、取证、状态赋值、各语言原文见 JourneyGraph.json。表中列出源代码声明的方向。京都重访模式下 keepBowl 前往 kyotoRevisitEnd。

| 事件 | 空间 | 器物面板 | 操作与方向 | 模块 |
| --- | --- | --- | --- | --- |
| molecule | garden | rotate | touchO → carbonylStudy · touchN → nitrogenStudy | narrative-tea.js |
| carbonylStudy | garden | rotate | revealBud → leafReveal · touchN → nitrogenStudy | narrative-tea.js |
| nitrogenStudy | garden | rotate | revealBud → leafReveal · touchO → carbonylStudy | narrative-tea.js |
| leafReveal | garden | rotate | followBasket → gardenArrival · revisitMolecule → molecule | narrative-tea.js |
| gardenArrival | garden | — | watchThumb → leafGesture · turnShoot → leafInspect · offerMature → leafCompare | narrative-tea.js |
| leafGesture | garden | rotate | takeShoot → leafInspect | narrative-tea.js |
| leafCompare | garden | rotate | compareTip → leafInspect | narrative-tea.js |
| leafInspect | garden | rotate | pinchTip → shootInHand · setSideBySide → leafCompare | narrative-tea.js |
| shootInHand | garden | — | placeBud → harvest | narrative-tea.js |
| harvest | garden | — | carryBasket → basketWalk · extraPicking → gatherExtra | narrative-tea.js |
| gatherExtra | garden | rotate | crossBridge → basketWalk | narrative-tea.js |
| basketWalk | garden | — | deliverBasket → workshop | narrative-tea.js |
| workshop | garden | — | chargePan → roastTurn | narrative-tea.js |
| roastTurn | garden | — | turnPan → roastLift · lingerPan → roastScorch | narrative-tea.js |
| roastScorch | garden | — | removePinch → roastLift | narrative-tea.js |
| roastLift | garden | — | transferLeaves → dryLeaves | narrative-tea.js |
| dryLeaves | garden | — | coolLeaves → jarLeaves | narrative-tea.js |
| jarLeaves | garden | — | sealJar → jarWalk | narrative-tea.js |
| jarWalk | garden | — | deliverJar → teaDoor | narrative-tea.js |
| teaDoor | teaRoom | — | clearStool → seatFirst · steadyKettle → potFirst | narrative-tea.js |
| seatFirst | teaRoom | — | passBasket → merchantWater | narrative-tea.js |
| potFirst | teaRoom | — | catchLid → merchantWater | narrative-tea.js |
| merchantWater | teaRoom | — | waterFirst → addLeaves | narrative-tea.js |
| addLeaves | teaRoom | — | coverLeaves → firstBreath1 | narrative-tea.js |
| decantTea | teaRoom | — | decant → returnTea | narrative-tea.js |
| returnTea | teaRoom | — | returnLiquor → secondBreath1 | narrative-tea.js |
| offerCup | teaRoom | — | sipTea → afterSip · liftLid → openLeaves | narrative-tea.js |
| openLeaves | teaRoom | — | takeOpenCup → afterSip | narrative-tea.js |
| afterSip | teaRoom | — | inspectInfusion → cupLens | narrative-tea.js |
| cupLens | teaRoom | brewCompare | compareShort → cupLens · compareLong → cupLens · recordTeaCompare → cupCompared | narrative-tea.js |
| cupCompared | teaRoom | brewCompare | lowerLens → salonArrival · repeatTeaCompare → cupLens | narrative-tea.js |
| kyotoArrival | kyoto | — | underEaves → kyotoPrepare · besideRoad → kyotoPrepare | narrative-tea.js |
| kyotoPrepare | kyoto | — | addSenchaLeaf → kyotoSteep | narrative-tea.js |
| kyotoSteep | kyoto | — | steepSencha → kyotoReady | narrative-tea.js |
| kyotoReady | kyoto | — | divideSencha → kyotoPoured | narrative-tea.js |
| kyotoPoured | kyoto | — | bringSenchaTray → kyotoGuests | narrative-tea.js |
| kyotoGuests | kyoto | — | braceLoad → kyotoFirst · lowStool → kyotoFirst · poetBowl → kyotoFirst | narrative-tea.js |
| kyotoFirst | kyoto | — | passNext → kyotoSecond | narrative-tea.js |
| kyotoSecond | kyoto | — | sketchSeats → kyotoVerse · readTeaBook → kyotoBook | narrative-tea.js |
| kyotoBook | kyoto | — | drawGathering → kyotoVerse | narrative-tea.js |
| kyotoVerse | kyoto | — | readVerse → kyotoPack · inspectFoot → kyotoPack | narrative-tea.js |
| kyotoPack | kyoto | — | keepBowl → londonCoffeeArrival · rearrange → kyotoArrival | narrative-tea.js |
| firstBreath1 | teaRoom | — | breathe → firstBreath2 · restLid → decantTea | narrative-tea.js |
| firstBreath2 | teaRoom | — | breathe → firstBreath3 · restLid → decantTea | narrative-tea.js |
| firstBreath3 | teaRoom | — | breathe → decantTea | narrative-tea.js |
| secondBreath1 | teaRoom | — | breathe → secondBreath2 · restLid → offerCup | narrative-tea.js |
| secondBreath2 | teaRoom | — | breathe → secondBreath3 · restLid → offerCup | narrative-tea.js |
| secondBreath3 | teaRoom | — | breathe → offerCup | narrative-tea.js |
| kyotoRevisitEnd | kyoto | — | viewBowl → cabinetArrival · revisitStall → kyotoArrival | narrative-tea.js |
| salonArrival | salon | — | salonApproach → salonCup | human-salon.js |
| salonCup | salon | — | salonLift → salonHeld | human-salon.js |
| salonHeld | salon | — | salonWalk → salonCarryWalk | human-salon.js |
| salonCarryWalk | salon | — | salonReachDesk → salonDesk | human-salon.js |
| salonDesk | salon | — | salonSetCup → salonPaper | human-salon.js |
| salonPaper | salon | — | salonTakePaper → salonSheetHeld | human-salon.js |
| salonSheetHeld | salon | — | salonLayPaper → salonCompose | human-salon.js |
| salonCompose | salon | — | salonSpring → salonMade · salonFriends → salonMade | human-salon.js |
| salonMade | salon | — | salonCarry → kyotoArrival · salonReframe → salonCompose | human-salon.js |
| londonCoffeeArrival | londonCoffee | — | enterButtons → londonCoffeePrep | v2-london.js |
| londonCoffeePrep | londonCoffee | — | grindBeans → londonGround | v2-london.js |
| londonGround | londonCoffee | — | tipGrounds → londonGroundsInPot | v2-london.js |
| londonGroundsInPot | londonCoffee | — | addHotWater → londonInfusing | v2-london.js |
| londonInfusing | londonCoffee | — | liftFromHeat → londonBrewed | v2-london.js |
| londonBrewed | londonCoffee | — | pourCoffee → londonPoured | v2-london.js |
| londonPoured | londonCoffee | — | layCup → londonPublicSheet | v2-london.js |
| londonPublicSheet | londonCoffee | handoff | readAlone → londonReadAlone · shareSheet → londonReadShared | v2-london.js |
| londonReadAlone | londonCoffee | — | returnIssue → londonDiscussion | v2-london.js |
| londonReadShared | londonCoffee | — | hearReader → londonDiscussion | v2-london.js |
| londonDiscussion | londonCoffee | text | replyMargin → londonDraft · replyPass → londonDraft · replyOwn → londonDraft / londonBlankReply | v2-london.js |
| londonBlankReply | londonCoffee | text | replyMargin → londonDraft · replyPass → londonDraft · replyOwn → londonDraft / londonBlankReply | v2-london.js |
| londonDraft | londonCoffee | handoff | submitReply → londonSubmitted | v2-london.js |
| londonSubmitted | londonCoffee | — | toMilan → milanArrival | v2-london.js |
| milanArrival | milan | — | watchBar → milanDose | human-coffee.js |
| milanDose | milan | — | doseGrounds → milanDosed | human-coffee.js |
| milanDosed | milan | — | lockPortafilter → milanLocked | human-coffee.js |
| milanLocked | milan | — | placeCup → milanCup | human-coffee.js |
| milanCup | milan | — | startPump → milanRunning | human-coffee.js |
| milanRunning | milan | — | stopPump → milanStopped | human-coffee.js |
| milanStopped | milan | — | liftShot → milanBar | human-coffee.js |
| milanBar | milan | — | splitShot → milanSamples | human-coffee.js |
| milanSamples | milan | — | addWater → milanDiluted | human-coffee.js |
| milanDiluted | milan | — | sameAmount → milanMenu · lessCaffeine → milanCheck | human-coffee.js |
| milanCheck | milan | — | compareAgain → milanDiluted | human-coffee.js |
| milanMenu | milan | — | readMenu → milanMenuRead | human-coffee.js |
| milanMenuRead | milan | cityMenu | traceRoute → seattleArrival | human-coffee.js |
| seattleArrival | seattle | — | chooseMeet → seattleOrder · chooseWork → seattleOrder · chooseGo → seattleOrder | human-coffee.js |
| seattleOrder | seattle | — | orderEspresso → seattleReady · orderLatte → seattleReady | human-coffee.js |
| seattleReady | seattle | — | makeOrder → seattlePickup · repeatOrder → seattleRepeat | human-coffee.js |
| seattleRepeat | seattle | — | repeatEspresso → seattleReady / seattleMismatch · repeatLatte → seattleReady / seattleMismatch | human-coffee.js |
| seattleMismatch | seattle | — | correctTicket → seattleRepeat | human-coffee.js |
| seattlePickup | seattle | handoff | carryToSeat → seattleStay · carryToDesk → seattleWork · carryToDoor → seattleGo | human-coffee.js |
| seattleStay | seattle | — | toLight → chemArrival | human-coffee.js |
| seattleWork | seattle | — | toLight → chemArrival | human-coffee.js |
| seattleGo | seattle | — | toLight → chemArrival | human-coffee.js |
| signalArrival | chemistry | signalLegend | testAdenosine → signalAdenosine · testCaffeine → signalCaffeine · cabinet → cabinetArrival | v2-molecule.js |
| signalAdenosine | chemistry | signalLegend | testAdenosine → signalAdenosine · testCaffeine → signalCaffeine · cabinet → cabinetArrival | v2-molecule.js |
| signalCaffeine | chemistry | signalLegend | testAdenosine → signalAdenosine · testCaffeine → signalCaffeine · cabinet → cabinetArrival | v2-molecule.js |
| chemArrival | chemistry | rotate | compare → chemIdentical / chemOffset | human-ending.js |
| chemOffset | chemistry | — | rotateAgain → chemArrival | human-ending.js |
| chemIdentical | chemistry | — | openMechanism → signalArrival | human-ending.js |
| cabinetArrival | cabinet | cabinet | 展柜操作 | human-ending.js |
