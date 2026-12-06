"use strict";
const V2Journey = (() => {
  const thesis = [
    "As tea and coffee preparation, including hot-water extraction, spread and was adapted across civilizations, caffeine’s stimulating effects and shared drinking helped shape East Asian tea rituals and aesthetics, public reading and discussion in European coffeehouses, and contemporary urban coffee consumption and social habits.",
    "随着茶与咖啡的制备和萃取技艺在不同文明间传播并被改造，咖啡因的提神作用与共饮实践，帮助塑造了东亚茶文化中的待客礼仪与审美实践、欧洲咖啡馆的公共阅读与思想交流，以及当代城市的咖啡消费与社交习惯。"
  ];
  const stops = [
    ["molecule","Inside a tea leaf|茶叶里的分子","Turn the structure. Which atoms will you recognise in a cup of coffee?|转动结构。在咖啡里，你还能认出哪些原子？"],
    ["gardenArrival","China to Japan · leaf to liquor|中国到日本 · 从叶到汤","Follow a shoot from the pan to the pot. What changes when you change only its time in water?|让一枚嫩梢从炒锅进入茶壶。只改变浸泡时间，什么会变？"],
    ["salonArrival","China to Japan · a gathering in ink|中国到日本 · 入画的茶会","Choose who enters your drawing. Compare the 1518 Huishan gathering with Xu Cishu’s 1597 tea writing.|决定把谁画进茶会，对读 1518 年惠山雅集与 1597 年许次纾的著述。"],
    ["kyotoArrival","China to Japan · an invitation to sencha|中国到日本 · 煎茶之邀","Divide the infusion and make room for a guest. What becomes possible once someone has both hands free?|分好茶，给客人腾出位置。双手腾出之后，他能参与什么？"],
    ["londonCoffeeArrival","Ottoman world to London · the readers’ table|奥斯曼世界到伦敦 · 读者的共桌","Prepare the coffee, place the reading sheet and send a response to the editor. Who gets to turn the next page?|煮咖啡、摆好读物，把回应投给编辑。谁能翻到下一页？"],
    ["milanArrival","Milan to Seattle · the espresso counter|米兰到西雅图 · 浓缩咖啡吧","Pull a shot, compare two equal samples, then decide who the cup is for and where it will be used.|做一份浓缩，比较两份等量的样品，再决定给谁用哪种杯、在哪里喝。"],
    ["chemArrival","The modern comparison bench|现代分子对照台","Compare tea and coffee at the level of the molecule. Which part of the story needs evidence from people and places?|对照两杯饮品的分子。故事的哪一部分还要向人、器物和场所寻找证据？"],
    ["cabinetArrival","Three cases in one cabinet|同一个展柜里的三个案例","Place a case first, then put your interpretation beside the sources.|把一个案例放在首位，将自己的解读与史料并排展示。"]
  ];
  const chapter = room => ({salon:2,kyoto:3,londonCoffee:4,milan:5,seattle:5,chemistry:6,cabinet:7}[room] ?? 1);
  return {thesis,stops,chapter};
})();
