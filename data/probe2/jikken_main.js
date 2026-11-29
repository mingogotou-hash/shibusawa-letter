/******/ (function(modules) { // webpackBootstrap
/******/ 	// The module cache
/******/ 	var installedModules = {};

/******/ 	// The require function
/******/ 	function __webpack_require__(moduleId) {

/******/ 		// Check if module is in cache
/******/ 		if(installedModules[moduleId])
/******/ 			return installedModules[moduleId].exports;

/******/ 		// Create a new module (and put it into the cache)
/******/ 		var module = installedModules[moduleId] = {
/******/ 			i: moduleId,
/******/ 			l: false,
/******/ 			exports: {}
/******/ 		};

/******/ 		// Execute the module function
/******/ 		modules[moduleId].call(module.exports, module, module.exports, __webpack_require__);

/******/ 		// Flag the module as loaded
/******/ 		module.l = true;

/******/ 		// Return the exports of the module
/******/ 		return module.exports;
/******/ 	}


/******/ 	// expose the modules object (__webpack_modules__)
/******/ 	__webpack_require__.m = modules;

/******/ 	// expose the module cache
/******/ 	__webpack_require__.c = installedModules;

/******/ 	// identity function for calling harmony imports with the correct context
/******/ 	__webpack_require__.i = function(value) { return value; };

/******/ 	// define getter function for harmony exports
/******/ 	__webpack_require__.d = function(exports, name, getter) {
/******/ 		if(!__webpack_require__.o(exports, name)) {
/******/ 			Object.defineProperty(exports, name, {
/******/ 				configurable: false,
/******/ 				enumerable: true,
/******/ 				get: getter
/******/ 			});
/******/ 		}
/******/ 	};

/******/ 	// getDefaultExport function for compatibility with non-harmony modules
/******/ 	__webpack_require__.n = function(module) {
/******/ 		var getter = module && module.__esModule ?
/******/ 			function getDefault() { return module['default']; } :
/******/ 			function getModuleExports() { return module; };
/******/ 		__webpack_require__.d(getter, 'a', getter);
/******/ 		return getter;
/******/ 	};

/******/ 	// Object.prototype.hasOwnProperty.call
/******/ 	__webpack_require__.o = function(object, property) { return Object.prototype.hasOwnProperty.call(object, property); };

/******/ 	// __webpack_public_path__
/******/ 	__webpack_require__.p = "";

/******/ 	// Load entry module and return exports
/******/ 	return __webpack_require__(__webpack_require__.s = 0);
/******/ })
/************************************************************************/
/******/ ([
/* 0 */
/***/ (function(module, exports) {

$(document).on('scrollup scrolldown', function (e) {
  $('html').toggleClass('g-html-showGnav', e.type === 'scrollup');
}).on('update', function () {
  var $el = $('.g-indexNav');
  $el.sticky('update');
  $el.sticky('update'); // call twice
}).on('click', 'a[href^="#"]', function (e) {
  e.preventDefault();
  var y = $($(this).attr('href')).offset().top;
  $('html, body').animate({ scrollTop: y - 80 }, 400, 'easeOutCubic');
}).on('click', '.g-footer_back2Top', function () {
  $('html, body').animate({ scrollTop: 0 }, 700, 'easeOutCubic');
}).on('click', '.g-accordion_hd', function () {
  var cls = 'g-accordion-on';
  var $nav = $('.g-indexNav');
  var $acc = $(this).closest('.g-accordion');
  var $body = $('.g-accordion_body', $acc);
  if ($body.is(':animated')) return;
  if ($.contains($nav[0], this)) {
    var $prev = $('.' + cls, $nav);
    if ($prev.length && $prev[0] !== $acc[0]) {
      $('.g-accordion_hd', $prev).trigger('click');
    }
  }
  $body.slideToggle(function () {
    return $(document).trigger('update');
  });
  $acc.toggleClass(cls);
});

$(function () {
  $('.g-accordion-on .g-accordion_body').css('display', 'block');

  var $win = $(window);
  var $doc = $(document);
  var $html = $('html');
  var $footer = $('.g-footer');

  var prevScrollTop = 0;
  var curScrollTop = 0;

  $('.g-gnav').sticky({ topSpacing: 0, zIndex: 10, className: 'g-sticky-on', wrapperClassName: 'g-sticky g-sticky-gnav' });
  $('.g-indexNav').sticky({ topSpacing: 88, bottomSpacing: 338, className: 'g-sticky-on', wrapperClassName: 'g-sticky' });

  $win.on('scroll', function () {
    var inView = $footer[0].getBoundingClientRect().top < $win.height();
    $html.toggleClass('g-html-stickyBack2Top', !inView);
    var top = $win.scrollTop();
    if (curScrollTop > prevScrollTop && curScrollTop > top) $doc.trigger('scrollup');else if (curScrollTop < prevScrollTop && curScrollTop < top) $doc.trigger('scrolldown');
    prevScrollTop = curScrollTop;
    curScrollTop = top;
  }).trigger('scroll');

  var hash = location.hash;
  if (/^#./.test(hash)) {
    (function () {
      var top = $(hash).offset().top;
      setTimeout(function () {
        return $win.scrollTop(top - 80);
      }, 100);
    })();
  }
});

/***/ })
/******/ ]);