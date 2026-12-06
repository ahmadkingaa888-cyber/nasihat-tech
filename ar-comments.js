/* Arabic interface for the comment widget.
   It rewrites the widget's English labels after the widget renders.
   Fails silently: if anything changes upstream, the widget keeps working in English. */
(function () {
  "use strict";

  var TEXT = {
    "Discussion": "التعليقات",
    "No comments yet, start the discussion.": "لسه مفيش تعليقات، ابدأ النقاش.",
    "Join the conversation below.": "شارك في النقاش تحت.",
    "Write a comment...": "اكتب تعليق...",
    "Comment": "تعليق",
    "In moderation": "قيد المراجعة",
    "Author": "الاسم",
    "Leave a comment": "اكتب تعليق",
    "Name": "الاسم",
    "Email (optional, never published)": "الإيميل (اختياري، مش هينشر)",
    "Email (required to be notified)": "الإيميل (مطلوب عشان يوصلك رد)",
    "Notify me of replies by email": "بلغني بالردود على الإيميل",
    "Write your comment...": "اكتب تعليقك...",
    "Supports **bold**, *italic*, `code` and [links](url)": "بيتقبل **عريض** و *مائل* و `كود` و [لينكات](url)",
    "Publish": "انشر",
    "Reply": "رد",
    "Cancel": "إلغاء",
    "Reply to": "رد على",
    "Thanks! Your comment is awaiting moderation.": "شكرًا! تعليقك مستني المراجعة.",
    "Comments are closed on this page.": "التعليقات مقفولة على الصفحة دي.",
    "New comments are paused on this site for now.": "التعليقات الجديدة متوقفة مؤقتًا.",
    "This comment was deleted.": "التعليق ده اتحذف.",
    "Your comment could not be sent. Please try again.": "تعليقك مبعتش، جرب تاني.",
    "Too many comments sent, please retry in a moment.": "تعليقات كتير في وقت قصير، جرب بعد شوية.",
    "Comments could not be loaded.": "التعليقات ماقدرتش تتحمل.",
    "Comments by": "التعليقات من",
    "list replies": "اعرض الردود",
    "loading": "بيتحمل..."
  };

  var RELATIVE = [
    [/^just now$/i, "دلوقتي"],
    [/^(\d+)\s*(s|sec|secs|second|seconds)\s+ago$/i, "من $1 ثانية"],
    [/^(\d+)\s*(m|min|mins|minute|minutes)\s+ago$/i, "من $1 دقيقة"],
    [/^(\d+)\s*(h|hr|hrs|hour|hours)\s+ago$/i, "من $1 ساعة"],
    [/^(\d+)\s*(d|day|days)\s+ago$/i, "من $1 يوم"],
    [/^(\d+)\s*(w|wk|wks|week|weeks)\s+ago$/i, "من $1 أسبوع"],
    [/^(\d+)\s*(mo|mos|month|months)\s+ago$/i, "من $1 شهر"],
    [/^(\d+)\s*(y|yr|yrs|year|years)\s+ago$/i, "من $1 سنة"]
  ];

  var ATTRS = ["placeholder", "aria-label", "title", "value"];

  function arabicFor(text) {
    var key = text.trim();
    if (!key) return null;
    if (Object.prototype.hasOwnProperty.call(TEXT, key)) return TEXT[key];
    for (var i = 0; i < RELATIVE.length; i++) {
      if (RELATIVE[i][0].test(key)) return key.replace(RELATIVE[i][0], RELATIVE[i][1]);
    }
    return null;
  }

  function fixTextNode(node) {
    try {
      var arabic = arabicFor(node.nodeValue || "");
      if (arabic !== null) node.nodeValue = arabic;
    } catch (e) {}
  }

  function fixAttributes(el) {
    try {
      for (var i = 0; i < ATTRS.length; i++) {
        var v = el.getAttribute && el.getAttribute(ATTRS[i]);
        if (!v) continue;
        var arabic = arabicFor(v);
        if (arabic !== null) el.setAttribute(ATTRS[i], arabic);
      }
    } catch (e) {}
  }

  function sweep(root) {
    if (!root) return;
    try {
      var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
      var node;
      while ((node = walker.nextNode())) fixTextNode(node);
      if (root.querySelectorAll) {
        var els = root.querySelectorAll("[placeholder],[aria-label],[title],[value]");
        for (var i = 0; i < els.length; i++) fixAttributes(els[i]);
      }
    } catch (e) {}
  }

  function start() {
    var host = document.getElementById("hakanai-connect");
    if (!host) return;
    var attempts = 0;
    var timer = setInterval(function () {
      try {
        var root = host.shadowRoot;
        if (root) {
          clearInterval(timer);
          sweep(root);
          try {
            new MutationObserver(function () { sweep(root); })
              .observe(root, { childList: true, subtree: true, characterData: true });
          } catch (e) {}
        } else if (++attempts > 80) {
          clearInterval(timer);
        }
      } catch (e) { clearInterval(timer); }
    }, 250);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
