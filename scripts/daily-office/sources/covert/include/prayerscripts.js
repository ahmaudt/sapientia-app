var debug=false
var ActiveOffice=''
var thisday
var septuagesima
var passionsunday
var trinity
var insertAdvent
var insertAshWed
var FirstAdventWeek
function setmorningorevening() {
    var date=new Date();
    style=document.getElementById("morningorevening")

    if (date.getHours() > 11) {
	style.innerHTML=".morning{display: none;}.evening{display: inline;}"
	ActiveOffice="Evening"
    } else {
	style.innerHTML=".morning {display: inline;}.evening {display: none;}"
	ActiveOffice="Morning"
    }
}
function OpeningSeason(n,me) { // n=0 return name to display; n=1 return index into OpeningSentences[]
    if (season=="Lent" || season=="Pre-Lent") {
        return(n==0?season:(thisday<passionsunday?"Penitential":"PassiontideAndHolyWeek"))
    } else if (season=="Holy Week" || season=="Good Friday") {
	return(n==0?season:"PassiontideAndHolyWeek")
    } else if (season=="Trinity") {
	if (todayIs(trinity)) return("Trinity Sunday")
	return(n==0?season:(me=="m"?"TrinityMorning":"TrinityEvening"))
    } else {
	return(season)
    }
}
function switchto(office) {
    ActiveOffice = (office=="evening") ? "Evening" : "Morning"
    var elements = document.getElementsByClassName((office=="evening") ? "morning" : "evening")
    for(var i = 0; i < elements.length; i++)
    {
	elements.item(i).style.display="none";
    }
    var elements = document.getElementsByClassName(office);
    for(var i = 0; i < elements.length; i++)
    {
	elements.item(i).style.display="inline";
    }
}

function LoadAddition(addition) {
    var xmlHttp;
    // Mozilla/Safari
    if (window.XMLHttpRequest) {
	xmlHttp = new XMLHttpRequest();
    }
    // IE
    else if (window.ActiveXObject) {
	xmlHttp = new ActiveXObject("Microsoft.XMLHTTP");
    }
    xmlHttp.open('GET', 'http://prayer.covert.org/'+addition+'.html', true);
    xmlHttp.onreadystatechange = function() {
	if (this.readyState == 4) {
	    var div=document.getElementById(addition)
	    div.innerHTML=this.responseText;
	    var x = div.getElementsByTagName("script"); 
	    for(var i=0;i<x.length;i++)
	    {
		eval(x[i].text);
	    }
	}
    }
    xmlHttp.send();
}

PsalmChoices= {} // {'choice1':[[p1,part],[p2],...], 'choice2':[...], ...}

function Psalms(Psalm,OfficeAppAlt) {
    var psalm_arrays=Psalm.split(' or ');
    for (var j=0; j<psalm_arrays.length; j++) {
	if (j>0) {
	    document.write(' or ') // deal with series > 2 if we ever hit it
	}
	var Psalm=psalm_arrays[j].replace(/^\s*/, "").replace(/\s*$/, "");
        var psalm_array=Psalm.split(',');
        if (psalm_array.length==1) {
	    var p=Psalm.split(':')
	    document.write('\
	    <a href="javascript:DisplayPsalmChoice(\''+OfficeAppAlt+j+'\',GoToPsalm,'+p[0]+');">Psalm '+Psalm+'</a> ');
	    LoadPsalmBook(PsalmBook(p[0]))
	    PsalmChoices[OfficeAppAlt+j]=[p]
        } else {
	    document.write('Psalms ');
	    var parray=[]
	    for (var i=0; i<psalm_array.length; i++) {
	        psalm=psalm_array[i].replace(/^\s*/, "").replace(/\s*$/, "");
	        if (psalm_array.length > 2) s='</a>, '; else s='</a> ';
		var p=psalm.split(':')
		document.write('<a href="javascript:DisplayPsalmChoice(\''+OfficeAppAlt+j+'\',GoToPsalm,'+p[0]+');">'+psalm+s)
	        if (i+2 == psalm_array.length) document.write('and ');
		LoadPsalmBook(PsalmBook(p[0]))
		parray[i]=p
	    }
	    PsalmChoices[OfficeAppAlt+j]=parray
        }
    }
    if (OfficeAppAlt.substr(-3)=='Alt') { /* Typically on the 31st */
        if ((OfficeAppAlt.substr(0,3)=='Mor')?ProperPsalm:ProperEveningPsalm) {
            document.write('appointed for today in the lectionary.');
        } else {
            document.write('appointed for '+weekday+' in Week '+WeekOfSeven+' of the 7-week cycle.');
        }
    } else {
	document.write('appointed in the lectionary for '+daytitle.split('<')[0]+'.');
    }
}

PsalmBooks=[] // 1 through 5 as needed to hold all Psalms used
function LoadPsalmBook(theBook) {
    if (PsalmBooks[theBook]!=null) return // only load each Book one time
    PsalmBooks[theBook]="Loading"
    var xmlHttp;
    // Mozilla/Safari
    if (window.XMLHttpRequest) {
	xmlHttp = new XMLHttpRequest();
    }
    // IE
    else if (window.ActiveXObject) {
	xmlHttp = new ActiveXObject("Microsoft.XMLHTTP");
    }
    xmlHttp.open('GET', 'http://prayer.covert.org/Psalter/Bk'+theBook+'.html', true);
    xmlHttp.onreadystatechange = function() {
	if (this.readyState == 4) {
	    //alert(this.readyState+" "+theBook+" "+this.responseText.slice(0,100))
	    //fix Psalms 33, 68, and 83 for reading aloud
	    PsalmBooks[theBook]=(theBook==1)?this.responseText.replace("Lord JEHOVAH",'<span style="font-variant:small-caps;">Lord</span>'):
	       (theBook==2)?this.responseText.replace("Name JAH",'Name the <span style="font-variant:small-caps;">Lord</span>'):
	       (theBook==3)?this.responseText.replace("JEHOVAH",'the <span style="font-variant:small-caps;">Lord</span>'):this.responseText
	    //Special cases for certain days
	    if (theBook==4 && day==19 && venitenote) {
		var spot="Psalm 95. <i>Venite, exultemus.</i>"
		var spot2="O COME"
		var spot3="into my rest."
		spot0=PsalmBooks[theBook].indexOf(spot)
		spot=spot0+spot.length
		spot2=PsalmBooks[theBook].indexOf(spot2)
		spot3=PsalmBooks[theBook].indexOf(spot3)+spot3.length
		PsalmBooks[theBook]=PsalmBooks[theBook].slice(0,spot0+2)+"&#97;"+
		PsalmBooks[theBook].slice(spot0+3,spot)+"<br><span class=rubric>&para; Because the Venite was today's Invitatory, the Psalmody begins with Ps&#97;lm 96.</span>"+
		PsalmBooks[theBook].slice(spot,spot2)+"<font color=grey>"+
		PsalmBooks[theBook].slice(spot2,spot3)+"</font>"+PsalmBooks[theBook].slice(spot3)
	    }
	}
    }
    xmlHttp.send();
}

PsalmPartTwoTitles = {
    "18":["Et retribuet mihi", {'1':['I',20],'21':['II',51]}],
    "37":["Novit Dominus", {'1':['I',17],'18':['II',41]}],
    "69":["Part II never used alone", {'1':['I',21]}],
    "78":["Quoties exacerbaverunt", {'1':['I',40],'41':['II',73]}],
    "89":["Tunc locutus es", {'1':['I',19],'20':['II',51]}],
    "104":["Part II never used alone", {'1':['I',23]}],
    "105":["Et intravit Israel", {'1':['I',22],'23':['II',44]}],
    "106":["Et fecerunt vitulum", {'1':['I',18],'19':['II',46]}],
    "107":["Posuit flumina", {'1':['I',32],'33':['II',43]}]
}

function findPos(obj) {
	var curtop = 0;
	if (obj.offsetParent) {
		do {
			curtop += obj.offsetTop;
		} while (obj = obj.offsetParent);
	return [curtop];
	}
}

function DisplayPsalmWithGlorias(container,text) {
    if(HolyPassionValue>3) {
	container.innerHTML='<font size="+1">'+text+'</font>'
        return
    }
    gloriapatri='GLORY be to the Father, and to the Son, * and to the Holy Ghost.<br>\
    As it was in the beginning, is now and ever shall be, * world without end. Amen.'
    var DPWGi=0;
    container.innerHTML='<font size="+1">'+text.replace(/<\/?p>/g,'').
	replace(/<BR>(\r\n|\n|\r)<B><BR>/gm,'<B>').replace(/<BR>(\r\n|\n|\r)<BR>(\r\n|\n|\r)(?!(Morn|Eve))/gm,'<br>').
	replace(/Psalm /g, function(m){return !DPWGi++ ? m : '</center></b>'+gloriapatri+'<br><br><b><center>Psalm '})+gloriapatri+'</font>'
}
    
function DisplayPsalmChoice(choice, GoToDayOrPsalm, DayOrPsalm, BoolEveningPsalms) {
    if ((container=document.getElementById(ActiveOffice+"Psalms"))!=null) {
        if(choice=="30day") {
	    text=PsalmBooks[ReadingBook(day,BoolEveningPsalms)]
	    if (text!="Loading") {
		tag='"Day'+(DayOrPsalm<31?DayOrPsalm:30)+ActiveOffice[0]+'"></a>'
		text=text.slice(text.indexOf(tag)+tag.length)+" " // in case lastIndexOf returns -1
		text=text.slice(0,text.toLowerCase().lastIndexOf('<a href'))+" "
		text=text.slice(0,text.toLowerCase().lastIndexOf('</font>'))+" "
		text=text.slice(0,text.search(/<a name="Day\d{1,2}[ME]"/i))
		if (day=='8'&&BoolEveningPsalms) {
		    var extratext=PsalmBooks[2]
		    if (extratext!="Loading") {
			extratext=extratext.slice(extratext.indexOf("Ps42")+10)
			text+="<P><B>"+extratext.slice(0,extratext.indexOf('<a name="Day9M">'))+"<p>"
		    } else {
			text+='<p><a href="http://www.covert.org/Psalter/Bk2.html#Ps42" target=_blank>Psalms 42 &amp; 43 are here.</a><p>'
		    }
		    
		}
		if(text.search(/<\/center>/i) < text.search(/<center>/i)) text="<center>"+text
		DisplayPsalmWithGlorias(container,text)
		window.scroll(0,findPos(document.getElementById(ActiveOffice+"PsalmsIntro")));
		return
	    }
	} else {
	    choice=PsalmChoices[choice] // array of psalms for this choice
	    combinedtext=""
	    for (psalm in choice) {
		psalm=choice[psalm]
		if (psalm.length>1) {
		    part=psalm[1]
		} else {
		    part=""
		}
		if (debug) alert(choice.toSource()+'\n'+psalm.toSource()+'\n'+part.toSource())
		psalm=psalm[0]
		text=PsalmBooks[PsalmBook(psalm)]
		if (text=="Loading") {
		    combinedtext="" // Load failed or not loaded yet, open in new tab
		    break
		}
		tag='"Ps'+psalm+'"></a>'
		text=text.slice(text.indexOf(tag)+tag.length)+" " // in case lastIndexOf returns -1
		text=text.slice(0,text.toLowerCase().lastIndexOf('<a href'))+" "
		text=text.slice(0,text.toLowerCase().lastIndexOf('</font>'))+" "
		text=text.slice(0,text.search(/<a name="Ps\d{1,3}"/i))+" "
		if (psalm!=119) text=text.slice(0,text.search(/<a name="Day\d{1,2}[ME]"/i))+" "
		text=text.slice(0,text.search(/<b><br>/i))
		if(text.search(/<\/center>/i) < text.search(/<center>/i)) text="<center>"+text
		text="<b>"+text
		if (part != "") {
		    tag="Psalm "+psalm
		    pshead=text.indexOf(tag)+tag.length
		    pstail=text.slice(pshead+1)
		    pshead=text.slice(0,pshead)
		    unsplitpart=part
		    part=part.split('-')
		    if (psalm!="119") {
			title=PsalmPartTwoTitles[psalm]
			if (title===undefined) {
			    title=''
			} else {
			    partinfo=title[1][part[0]]
			    if (part.length>1) {
				if (partinfo===undefined) {
				    title=''
				} else {
				    if (partinfo[0]=='II') {
					title=title[0]
				    } else {
					title=''
				    }
				    if (part[1]==partinfo[1]) {
					part=[partinfo[0]] // Can convert back to a I or II
				    }
				}
			    } else {
				if (part[0]=='II') {
				    title=title[0]
				} else {
				    title=''
				}
			    }
			}
			if (part.length>1) {
			    text=pshead+':'+unsplitpart+". "
			    if (part[0]!='1') {
				pstail="</center></b>&nbsp;<br>"+pstail.slice(pstail.indexOf('\n'+part[0]+'&'))
				if (title!='') text+='<i>'+title+".</i>"
			    }
			    var end=pstail.indexOf('\n'+(parseInt(part[1])+1)+'&')
			    if (end>0) {
				text+=pstail.slice(0,end)
			    } else {
				combinedtext='' // Something is wrong
				break
			    }
			} else {
			    if (part[0]=="I") {
				text=pshead+": Part I. "+pstail.slice(0,pstail.search(/&nbsp;<br>/))
			    } else {  // Must be II
			        text=pshead+": Part II. <i>"+title+".</i></center></b>"+pstail.slice(pstail.search(/&nbsp;<br>/))
			    }
			}
		    } else { // Psalm 119
			if (part[0]!="I") {
			    pstail=pstail.slice(pstail.indexOf(part[0]+". <i>"))
			    var brloc=pstail.indexOf('<BR>')
			    pstail=" "+pstail.slice(0,brloc)+"</B>"+pstail.slice(brloc)
			}
			if (part[1]=="XXII") pstail=pstail.slice(0,pstail.lastIndexOf('<a'))
			else {
			    tag=part[1]+". <i>"
			    end119=pstail.indexOf(tag)+tag.length
			    end119+=pstail.slice(end119).indexOf('<i>')
			    pstail=pstail.slice(0,end119)
			    pstail=pstail.slice(0,pstail.lastIndexOf('<BR>'))
			}
			while ((dayloc=pstail.indexOf('<a')) > 0) { // add 24 to skip first <P>
			    dayend=dayloc+pstail.slice(dayloc+24).indexOf('<P>')+27 // 24+3
			    pstail=pstail.slice(0,dayloc)+"<br><br>"+pstail.slice(dayend)
			}
			text=pshead+". "+pstail
		    }
		}
		if (text!='') combinedtext+="<p>"+text+"</p>"
	    }
	    if (combinedtext!="") {
		DisplayPsalmWithGlorias(container,combinedtext)
		window.scroll(0,findPos(document.getElementById(ActiveOffice+"PsalmsIntro")));
		return
	    }
	}
    }
    if(container!=null) container.innerHTML=''
    GoToDayOrPsalm(DayOrPsalm,BoolEveningPsalms) // If no return executed before now, load in new tab
}

function DisplayPsalms(AppointedPsalm, Office, AlternatePsalm) {
    if (AppointedPsalm == "") {
	LoadPsalmBook(ReadingBook(day,(Office=="Evening")))
	if (day=='8'&&Office=="Evening") LoadPsalmBook(2) // 8-Eve spans to next book
	document.write('\
<a href="javascript:\
DisplayPsalmChoice('+"'30day',GoToReading,day,"+
(Office=="Evening")+')">The Psalms for the '+Office+' of Day '+day+'</a> \
in the traditional 30-day cycle.')
        if (day==31) document.write(' <i>(Day 31 repeats Day 30.)</i>')
    } else {
	Psalms(AppointedPsalm,Office+"App")
    }
    if (AlternatePsalm != "") {
	document.write('<br>Alternatively ')
	Psalms(AlternatePsalm,Office+"Alt");
    }
}

function Collects() {
    var feria = (daytitle.indexOf("Feria") > -1 || daytitle.indexOf("Weekday before Advent") > -1 )
    var octave = (daytitle.indexOf("Octave") > -1)
    if (octave || feria || weekday == "Sunday") {
	document.write(document.getElementById("SundayCollect").innerHTML.replace(/Amen\./g,"<i>Amen.</i>"))
	if (insertAdvent && FirstAdventWeek) insertAdvent=false // don't put Advent Collect in twice
	// If Feria + an optional memorial put "and/or" before addl collect(s)
	if (feria && daytitle.indexOf("<br>") > -1) {
	    document.write("<p><i>and/or</i></p>");
	}
	if (octave && daytitle.indexOf("<br>") > -1) {
	    document.write("<p><i>Additionally, the following Collect may be said:</i></p>");
	}
    }
}
function AdventCollect() {
    if (insertAdvent) document.write(document.getElementById("AdventCollect").innerHTML)
    if (insertAshWed) document.write(document.getElementById("AshWedCollect").innerHTML)
}
BibleBookAbbreviations = {
    'Gn':['Genesis','Book of'], 'Ex':['Exodus','Book of'], 'Lv':['Leviticus','Book of'], 'Nm':['Numbers','Book of'], 'Dt':['Deuteronomy','Book of'],
    'Jos':['Joshua','Book of'], 'Jgs':['Judges','Book of'], 'Ru':['Ruth','Book of'], 'Sm':['Samuel','* Book of'], 'Kgs':['Kings','* Book of'], 'Chr':['Chronicles','* Book of'],
    'Ezr':['Ezra','Book of'], 'Neh':['Nehemiah','Book of'], 'Tb':['Tobit','Book of'], 'Jdt':['Judith','Book of'], 'Est':['Esther','Book of'], 'Jb':['Job','Book of'],
    'Ps':['Psalm','Book of'], 'Pss':['Psalms','Book of'], 'Prv':['Proverbs','Book of'], 'Eccl':['Ecclesiastes','Book of'], 'Sg':['Song of Songs',''],
    'Wis':['Wisdom','Book of'], 'Sir':['Ecclesiasticus','Book of'], 'Is':['Isaiah','Book of the Prophet'], 'Jer':['Jeremiah','Book of the Prophet'], 'Lam':['Lamentations','Book of'],
    'Bar':['Baruch','Book of'], 'Ez':['Ezekiel','Book of the Prophet'], 'Dn':['Daniel','Book of the Prophet'], 'Hos':['Hosea','Book of the Prophet'], 'Jl':['Joel','Book of the Prophet'], 'Am':['Amos','Book of the Prophet'],
    'Ob':['Obadiah','Book of the Prophet'], 'Jon':['Jonah','Book of the Prophet'], 'Mi':['Micah','Book of the Prophet'], 'Na':['Nahum','Book of the Prophet'], 'Hb':['Habakkuk','Book of the Prophet'], 'Zep':['Zephaniah','Book of the Prophet'],
    'Hg':['Haggai','Book of the Prophet'], 'Zec':['Zechariah','Book of the Prophet'], 'Mal':['Malachi','Book of the Prophet'], 'Mc':['Maccabees','* Book of'],
    'Mt':['Matthew','Holy Gospel according to Saint'], 'Mk':['Mark','Holy Gospel according to Saint'], 'Lk':['Luke','Holy Gospel according to Saint'], 'Jn':['John','Holy Gospel according to Saint'], 'Acts':['Acts of the Apostles','Book of the'],
    'Rom':['Romans','Letter of Saint Paul to the'], 'Cor':['Corinthians','* Letter of Saint Paul to the'], 'Gal':['Galatians','Letter of Saint Paul to the'], 'Eph':['Ephesians','Letter of Saint Paul to the'], 'Phil':['Philippians','Letter of Saint Paul to the'],
    'Col':['Colossians','Letter of Saint Paul to the'], 'Thes':['Thessalonians','* Letter of Saint Paul to the'], 'Tm':['Timothy','* Letter of Saint Paul to'], 'Ti':['Titus','Letter of Saint Paul to'], 'Phlm':['Philemon','Letter of Saint Paul to'],
    'Heb':['Hebrews','Letter to the'], 'Jas':['James','Letter of Saint'], 'Pt':['Peter','* Letter of Saint'], // John's letters same as Gospel,
    'Jude':['Jude','Letter of Saint'],                                // Jude not abbreviated
    'Rv':['Revelation','Book of'],
    'Song':['Song of the Three Holy Children','']
}

function Lesson(lesson) {
    var splitstr = document.getElementById(lesson+"Head").innerHTML.split(/\s+/)
    var before=true
    var l=splitstr.length
    for (var i=0; i<l; i++) {
	if (before) {
	    if (splitstr[i] == 'Lesson:') before=false
	} else { // first Abb after 'Lesson:' replaced with lookup
	    if (/^[A-Z][a-z]{1,7}$/.test(splitstr[i])) {
		bookinfo=BibleBookAbbreviations[splitstr[i]] || splitstr[i]
		if (typeof(bookinfo) === 'object') {
		    announce=BibleBookAbbreviations[splitstr[i]][1]
		    bookinfo=BibleBookAbbreviations[splitstr[i]][0]
		    if(/^[1-3]$/.test(splitstr[i-1])) {
			if (bookinfo == 'John') announce='* Letter of'
			if (announce[0] == '*')announce={'1':'First','2':'Second','3':'Third'}[splitstr[i-1]]+announce.slice(1)
		    }
		    splitstr[l]='A Lesson from the '+announce+' '+bookinfo+'.'
		}
		splitstr[i]=bookinfo
		break
	    }
	}
    }
    document.write(splitstr.join(' '))
    document.write(document.getElementById(lesson).innerHTML.replace(/[0-9*]/g,'').
      replace(/LORD/g,'<span style="font-variant:small-caps;">Lord</span>').
      replace(/GOD/g,'<span style="font-variant:small-caps;">God</span>'))
}
EndLesson="<p>Here endeth the Lesson.</p>"
function mmdd(date) {
    var m=date.getMonth()+1
    var d=date.getDate()
    return ""+((m<10)?"0":"")+m+((d<10)?"0":"")+d
}

function LoadAdjacent(mmdd,id,text) {
    var xmlHttp;
    // Mozilla/Safari
    if (window.XMLHttpRequest) {
	xmlHttp = new XMLHttpRequest();
    }
    // IE
    else if (window.ActiveXObject) {
	xmlHttp = new ActiveXObject("Microsoft.XMLHTTP");
    }
    xmlHttp.open('HEAD', 'http://prayer.covert.org/tomorrow/'+mmdd+'/index.html', true);
    xmlHttp.onreadystatechange = function() {
	if (this.readyState == 4) {
	    var buttontext='<a class=btn href="/tomorrow/'+mmdd+'">'+text+"</a>" // assume found
	    if (this.status != 200) {
	        //alert(id+" "+text+" "+this.responseText+" "+this.status+" "+this.statusText+" "+this.getAllResponseHeaders())
		if (id=='toprightbtn') return // no more future
		buttontext='<a class=btn href="/tomorrow/">Tomorrow</a>'
	    }
	    if (id=='topleftbtn') buttontext='<a class=btn href="/">Today</a>'+buttontext
	    document.getElementById(id).innerHTML=buttontext
	}
    }
    xmlHttp.send();
}


function tomorrowbtn() {
    var today=new Date()
    var monthnames=["January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"]
    if (location.pathname.split('/').join('')=='') {
	if (day != today.getDate() || month != monthnames[today.getMonth()])
	    window.location.assign(today.getDate()+monthnames[today.getMonth()]+"/")
	document.write('<span class=toprightbtn><a class=btn href="tomorrow/">Tomorrow</a></span>\
	<span class=topleftbtn><a class=btn href="yesterday/">Yesterday</a></span>')
    } else {
	if (day == today.getDate() && month == monthnames[today.getMonth()]) return
	// Assumption in this code: since we are working with "tomorrow" 
	// or "tomorrow/mmdd", the date of the file is always greater than today.
	// So if the month in the file is less than today.getMonth(), we must add 1 to 
	// today.getFullYear to get the year for this file before doing 
	// date math
	var filemonth=monthnames.indexOf(month) // cannot proceed if month is misspelled in file
	if (location.pathname.split('/')[1]=='tomorrow' && filemonth>=0) {
	    document.write('<span class=toprightbtn id=toprightbtn></span>')
	    var fileyear=today.getFullYear()
	    if (filemonth<today.getMonth()) fileyear++
	    //var filedate=new Date(fileyear,filemonth,day)
	    var iday=parseInt(day,10)  // be sure
	    var prevdate=new Date(fileyear,filemonth,iday-1)
	    var nextdate=new Date(fileyear,filemonth,iday+1)
	    var prevmmdd=mmdd(prevdate)
	    var nextmmdd=mmdd(nextdate)
	    if (location.pathname.split('/')[2]=='') { // just /tomorrow/
		document.write('<span class=topleftbtn><a class=btn href="/">Today</a></span>')
	    } else {
		document.write('<span class=topleftbtn id=topleftbtn></span>')
		LoadAdjacent(prevmmdd,'topleftbtn',monthnames[prevdate.getMonth()]+" "+prevdate.getDate())
	    }
	    LoadAdjacent(nextmmdd,'toprightbtn',monthnames[nextdate.getMonth()]+" "+nextdate.getDate())
	} else {
	    document.write('<span class=toprightbtn><a class=btn href="/">Today</a></span>')
	}
    }
}
function Easter(year) { // returns new Date object
    var a=year%19
    var b=Math.floor(year/100)
    var c=year%100
    var d=Math.floor(b/4)
    var e=b%4
    var f=Math.floor((b+8)/25)
    var g=Math.floor((b-f+1)/3)
    var h=(19*a+b-d-g+15)%30
    var i=Math.floor(c/4)
    var k=c%4
    var L=(32+2*e+2*i-h-k)%7
    var m=Math.floor((a+11*h+22*L)/451)
    var h114=h+L-7*m+114
    var n=Math.floor(h114/31)
    var p=h114%31+1
    return new Date(p+' '+['March','April'][n-3]+" "+year)
}
function todayIs(day) {
    return thisday.getTime() === day.getTime()
}
function properCalcs() { // One day is 86400000 //
  function eve(day) {
    return (day-thisday==86400000)
  }
  function octave(day) {
    return (thisday >= day && thisday-day <= 7*86400000)
  }
    thisday=new Date(day+" "+month+" "+year)
    // Note: this sets local time to zero hours.  yyyy-mm-dd sets UTC time to zero hours
    weekday=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'][thisday.getDay()]
    var epiphany=new Date("6 Jan "+year)
    // If it's moved to the Sunday on the 2nd through 8th
    Jan6weekday=epiphany.getDay()
    if (Jan6weekday!=0) epiphany.setDate((Jan6weekday<5?6:13)-Jan6weekday)
    var epiphany2=new Date("20 Jan "+year)
    epiphany2.setDate(epiphany2.getDate()-epiphany2.getDay())
    var candlemas=new Date("2 Feb "+year)
    var easterday=Easter(year)
    septuagesima=new Date(easterday)
    septuagesima.setDate(easterday.getDate()-63)
    var ashwed=new Date(easterday)
    ashwed.setDate(easterday.getDate()-46)
    passionsunday=new Date(easterday)
    passionsunday.setDate(easterday.getDate()-14)
    var palmsunday=new Date(easterday)
    palmsunday.setDate(easterday.getDate()-7)
    var wedholyweek=new Date(easterday)
    wedholyweek.setDate(easterday.getDate()-4)
    var maundy=new Date(easterday)
    maundy.setDate(easterday.getDate()-3)
    var ascension=new Date(easterday)
    ascension.setDate(easterday.getDate()+39)
    var whitsunday=new Date(easterday)
    whitsunday.setDate(easterday.getDate()+49)
    trinity=new Date(easterday)
    trinity.setDate(easterday.getDate()+56)
    var christmas=new Date("25 Dec "+year)
    var advent=new Date(christmas)
    advent.setDate(christmas.getDate()-21-(christmas.getDay()==0?7:christmas.getDay()))
    var gaudete=new Date(advent)
    gaudete.setDate(advent.getDate()+14)
    Octave=""
    eveningseason=""
    ClosingAlleluia=""
  function properPsalm(eveOf) { // omitted or true for just eve
      if (!eveOf) { // null
	  if (AltPsalm!='') Psalm=AltPsalm
	  AltPsalm=''
      }
      if (AltEveningPsalm!='') EveningPsalm=AltEveningPsalm
      AltEveningPsalm=''
  }
  function checkcalendar() {
    if (thisday < epiphany) {
	season="Christmas"
	if (day==1) {
	    Octave="Christmas"
	    MorningInvitatoryAntiphon='' // Christmas Invitatory with no Antiphon
	} else {
	    MorningInvitatoryAntiphon='LateChristmas'
	}
	if (eve(epiphany)) eveningseason="Epiphany"
	return
    }
    if (thisday < septuagesima) {
	season="Epiphany"
	if (thisday < epiphany2) {
	    MorningInvitatoryAntiphon='Epiphany1'
	    if (todayIs(epiphany)) properPsalm()
	} else {
	    MorningInvitatoryAntiphon='Epiphany2'
	}
	if (eve(septuagesima)) eveningseason="Pre-Lent"
	return
    }
    
    if (thisday < ashwed) {
	season="Pre-Lent"
	MorningInvitatoryAntiphon='Pre-Lent'
	if (eve(ashwed)) eveningseason="Lent"
	return
    }
    
    if (thisday < palmsunday) {
	if (todayIs(ashwed)) {
	    BenedictusAntiphon="AshWednesday"
	    MagnificatAntiphon="AshWednesday"
	} else {
	    insertAshWed=true
	}
	season="Lent"
	if (thisday < passionsunday) {
	    MorningInvitatoryAntiphon='Lent'
	} else {
	    MorningInvitatoryAntiphon='Passion'
	    HolyPassionValue=1 // Passion Week
	    if (eve(palmsunday)) eveningseason="Lent" // No EP1 AshWed collect
	}
	return
    }

    if (thisday < easterday) {
	MorningInvitatoryAntiphon='' // no antiphon Fri/Sat
	HolyPassionValue=4 // Thursday, Friday, and Saturday
	if (thisday > maundy) {	                  
	    season="Good Friday" // And Holy Saturday since vespers precedes vigil
	    return
	}
	season="Holy Week"
	MorningInvitatoryAntiphon='Passion' // Mon-Thurs
	if (todayIs(maundy)) return
	if (todayIs(palmsunday)) {
	    HolyPassionValue=2
	} else {
	    HolyPassionValue=3 // Mon/Tue/Wed
	}
	return
    }
    if (thisday < ascension) {
	season="Eastertide"
	if (octave(easterday)) {
	    Octave="Easter"
	    MorningInvitatoryAntiphon="" // No Antiphon on Pascha Nostrum
	    ClosingAlleluia=" Alleluia. Alleluia." // Easter Octave and Day of Pentecost
	} else {
	    MorningInvitatoryAntiphon="Easter"
	}
	if (eve(ascension)) {
	    MorningInvitatoryAntiphon="Ascension" // I question this!
	    eveningseason="Ascensiontide"
	}

	return
    }

    if (thisday < whitsunday) {
	season="Ascensiontide"
	MorningInvitatoryAntiphon="Ascension"
	if (eve(whitsunday)) {
	    eveningseason="Whitsuntide"
	}
	return
    }
    
    if (thisday < trinity) {
	Octave="Pentecost"
	season="Whitsuntide"
	MorningInvitatoryAntiphon="Whitsuntide"
	if (weekday=="Sunday") {
	    ClosingAlleluia=" Alleluia. Alleluia." // Easter Octave and Day of Pentecost
	}
	if (eve(trinity)) {
	    eveningseason="Trinity"
	}
	return
    }
    
    if (thisday < advent) {
	season="Trinity"
        if (todayIs(trinity)) {
	    MorningInvitatoryAntiphon="Trinity"
        } else {
	    MorningInvitatoryAntiphon="Trinity"+(day%3+1)
	    if (eve(advent)) {
	        eveningseason="Advent"
	    }
	}
	return
    }

    if (thisday < christmas) {
        season="Advent"
	insertAdvent=true
	if (thisday < gaudete) {
	    MorningInvitatoryAntiphon="Advent1"
	    var x=new Date(advent)
	    x.setDate(advent.getDate()+7)
	    FirstAdventWeek=(thisday < x)
	} else {
	    MorningInvitatoryAntiphon="Advent2"
	    if (eve(christmas)) eveningseason="Christmas"
	}
	return
    }
    season="Christmas"
    Octave="Christmas"
    MorningInvitatoryAntiphon='' // Christmas Invitatory with no Antiphon
  }
    checkcalendar()
    // Evening Antiphon AlmaRedemptorisMater AveReginaCoelorum ReginaCoeli
    if (eveningseason=="Advent" || season=="Advent" || season=="Christmas"
        || thisday <= candlemas)
    {
      EveningHymn="AlmaRedemptorisMater"
      if (todayIs(candlemas))
        properPsalm()
      else if (eve(candlemas) && weekday=="Saturday") // 1st evensong only when Feb 2nd is Sunday
        properPsalm(true)
    }
    else if (thisday < maundy)
      EveningHymn="AveReginaCoelorum"
    else if (thisday >= easterday && thisday < trinity && !eve(trinity))
      EveningHymn="ReginaCoeli"
    else if (thisday >= trinity || eve(trinity))
      EveningHymn="SalveRegina"
    else
      EveningHymn="" // None during Triduum

    // Proper Psalm (not 30 day cycle) on these days
    if (HolyPassionValue >= 2) properPsalm()
    else if (eve(palmsunday)) properPsalm(true)
    else {
	var holydays=[ christmas, epiphany, // candlemas handled above
		easterday, ascension, whitsunday, trinity]
	for (holyday in holydays) {
	    if (todayIs(holydays[holyday])) {
	        properPsalm()
		break
	    }
	    if (eve(holydays[holyday])) {
	        properPsalm(true)
		break
	    }
	}
	if (AltPsalm != '') { // not already caught above
	    var holydays=['ANNUNCIATION','TRANSFIGURATION','ALL SAINTS',
	    		'THANKSGIVING']
	    for (holyday in holydays) {
	    	if (daytitle.indexOf(holydays[holyday]) >= 0) {
		    properPsalm()
		    break
	    	}
	    	if (eveningtitle.indexOf(holydays[holyday]) >= 0) {
		    properPsalm(true)
		    break
	    	}
	    }
	}
    }
    
    // Athanasian Creed on these Days
    if (Creed=="")
    var holydays=['Saint Athanasius','NATIVITY OF THE LORD',
    'EPIPHANY OF THE LORD','MATTHIAS','EASTER DAY','ASCENSION OF THE LORD',
    'WHITSUNDAY','NATIVITY OF SAINT JOHN THE BAPTIST','SAINT JAMES',
    'SAINT BARTHOLOMEW','SAINT MATTHEW','SAINTS SIMON AND JUDE',
    'SAINT ANDREW','TRINITY SUNDAY']
    for (holyday in holydays) {
	if (daytitle.indexOf(holydays[holyday]) >= 0) {
	    Creed="Athanasian"
	    break
	}
    }
    
}
HolyPassionValue=0 // 0 if not, 1 if Passion Week, 2 if Palm Sunday,
                   //  3 if Holy Mon/Tue/Wed, 4 if Holy Thu, 5 if Holy Fri/Sat
                   //  Set when properCalcs() executes

function checkGloria(n,id) { // n==1 Responsory Text or Morning Invitatory, 2 All other
    if (HolyPassionValue > (n==1?0:3)) {
	var span=document.getElementById(id)
	if (id == 'Responsory' || id == 'ResponsoryChant' || id == 'ResponsoryE' || id == 'ResponsoryEChant') {
	    if (HolyPassionValue > 3) text="<span class=rubric>&para; Except that beginning Maundy Thursday, Gloria Patri is omitted throughout the service.</span>"
	    else if (id == 'Responsory' || id == 'ResponsoryChant') {
		text="<span class=rubric>&para; Except that beginning Passion Sunday, Gloria Patri is omitted from the Invitatory Psalm and all responsories.</span>"
	    }
	    else if (id == 'ResponsoryE' || id == 'ResponsoryEChant') {
		text="<span class=rubric>&para; Except that beginning Passion Sunday, Gloria Patri is omitted from all responsories.</span>"
	    }
	    else text=""
	} else text=""
	span.innerHTML=span.innerHTML.slice(0,span.innerHTML.search(/BeginGloria/))+
		span.innerHTML.slice(span.innerHTML.search(/EndGloria/)+9)+text
    }
}
function lent() {
    return (season.indexOf("Lent") >= 0 || season=="Holy Week" || season=="Good Friday")
}
function eastertide() {
    return (season=="Eastertide" || season=="Ascensiontide")
}
function checkAlleluia(id,r) {
    if (lent() || eastertide()) {
	var span=document.getElementById(id)
	span.innerHTML=span.innerHTML.slice(0,span.innerHTML.search(/<!-- BeginAlleluia -->/))+
	 r+span.innerHTML.slice(span.innerHTML.search(/<!-- EndAlleluia -->/))
	return
     }
}
function checkRefer() {
    if(document.referrer.indexOf('countdown.html')>0) {
        setTimeout(function() {
	    window.scroll(0,findPos(document.getElementById('starthere')))
	} , 5000);
    }
}
