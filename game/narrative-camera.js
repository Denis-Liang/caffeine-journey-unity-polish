"use strict";
const NarrativeCamera = (() => {
  // A face and the evidence on the table share the frame. Wider masters are
  // retained for stages where a visitor chooses between several recipients.
  const setups = {
    readingTable:[[1.94,1.61,1.78],[-.19,.21,.04],45],
    readingAlone:[[.57,1.46,1.87],[-1.12,.15,.10],42],
    sharedPages:[[2.13,1.51,1.49],[.56,.17,.04],42],
    repeatOrder:[[-1.93,1.55,2.21],[-.47,.19,-.07],43],
    cupCounter:[[2.64,2.02,2.80],[.64,.11,.27],49],
    pulledChair:[[2.65,1.47,2.07],[1.03,.17,.20],43],
    travelCup:[[-2.32,1.73,3.12],[-.36,.18,-.13],47],
    mp: [[.20,1.06,2.48],[-1.70,.45,-.09],38],
    hostess: [[-.02,.93,2.07],[-.45,.48,-1.24],37],
    keeper: [[-.09,1.23,2.36],[1.56,.62,-.02],37],
    trader: [[-.79,1.02,2.09],[.79,.50,-1.13],37],
    petition: [[.73,1.34,2.76],[-.33,.40,-.36],40],
    wardEvidence: [[.06,1.20,2.31],[.08,.28,.13],39],
    bedside: [[.47,.84,2.12],[-1.08,.34,.34],35],
    colleague: [[-.84,.85,2.11],[.52,.38,.10],37],
    scribe: [[.08,1.18,2.47],[-1.24,.34,-.09],39],
    nursery: [[-.46,1.20,2.75],[.46,.48,-.14],38],
    shelf: [[.49,.99,2.26],[.04,.48,-.09],36],
    labelPress: [[.16,1.04,1.79],[-.36,.24,-.33],40],
    ink: [[.20,1.68,2.20],[-.13,.20,.06],38],
  };
  const beats={
    viennaReading:"readingTable",viennaSolo:"readingAlone",viennaShared:"sharedPages",
    seattleRepeat:"repeatOrder",seattleMismatch:"repeatOrder",
    seattlePickup:"cupCounter",seattleStay:"pulledChair",seattleGo:"travelCup",
    originFold:"labelPress",
    mpFirst:"mp",keeperFirst:"keeper",traderFirst:"trader",returnHostess:"hostess",
    customsDuty:"petition",customsReturn:"petition",cantonDeclined:"scribe",cantonRead:"scribe",
    assamPlantCredit:"nursery",assamOneName:"ink",originClaim:"shelf",originAgreement:"ink",
    familyCards:"wardEvidence",familyTrial:"wardEvidence",familyOverreach:"wardEvidence",
    officeLunch:"colleague",familyListen:"bedside",familyQuestion:"bedside",familyPause:"bedside",
  };
  function get(beat){
    const v=setups[beats[beat]];
    return v ? {eye:v[0],target:v[1],fov:v[2]} : null;
  }
  return {get};
})();
