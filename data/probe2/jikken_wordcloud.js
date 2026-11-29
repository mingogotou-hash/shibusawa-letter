d3.json("top_keywords.json", function(data){
	var w = $('.g-tagCloud').innerWidth() - 30,
		h = parseInt(w * 0.6);

	var random = d3.random.irwinHall(2)

	var countMax = d3.max(data, function(d){ return d.count} );
	var sizeScale = d3.scale.linear().domain([0, countMax]).range([10, 100])
	var colorScale = d3.scale.category20();

	var words = data.map(function(d) {
		return {
		text: d.word,
		url: d.url,
		size: sizeScale(d.count) //頻出カウントを文字サイズに反映
		};
	});

	d3.layout.cloud().size([w, h])
		.words(words)
		.padding(5)
		.rotate(function() { return Math.round(1-random()) *90; }) //ランダムに文字を90度回転
		.font("Impact")
		.fontSize(function(d) { return d.size; })
		.on("end", draw) //描画関数の読み込み
		.start();

	//wordcloud 描画
	function draw(words) {
		d3.select("#keywordsList")
		.append('svg')
		.attr({
			"width": w,
			"height": h
		})
		.append("g")
		.attr("transform", "translate(" + w/2 + "," + h/2 + ")")
		.selectAll("text")
		.data(words)
		.enter()
		.append("text")
		.style({
			"font-family": "'ヒラギノ明朝 Pro W3','Hiragino Mincho Pro','ＭＳ Ｐ明朝','MS PMincho',serif",
			"font-size":function(d) { return d.size + "px"; },
			"fill": function(d, i) { return colorScale(i); },
			"cursor": "pointer"
		})
		.attr({
			"text-anchor":"middle",
			"transform": function(d) {
				return "translate(" + [d.x, d.y] + ")rotate(" + d.rotate + ")";
			}
		})
		.text(function(d) { return d.text; })
		.on("mouseover", function(d) {
			  d3.select(this).transition()
				  .ease('cubic-out')
				  .duration('200')
				  .style('font-size', (d.size * 1.3) + "px")
				  .style('fill', '#45517f');
		})
		.on("mouseout", function(d, i) {
			  d3.select(this).transition()
				  .ease('cubic-out')
				  .duration('200')
				  .style('font-size', d.size + "px")
				  .style('fill', colorScale(i));
		})
		.on("click", function(d, i) { 
			//alert(d.url);
			location.href = d.url;
		});
	}
	
	
	$(window).bind("resize.cloud", function() {
		w = $('.g-tagCloud').innerWidth() - 30,
		h = parseInt(w * 0.6);
		
		$("#keywordsList").empty();
		d3.layout.cloud().size([w, h])
		.words(words)
		.padding(5)
		.rotate(function() { return Math.round(1-random()) *90; }) //ランダムに文字を90度回転
		.font("Impact")
		.fontSize(function(d) { return d.size; })
		.on("end", draw) //描画関数の読み込み
		.start();
	});
});