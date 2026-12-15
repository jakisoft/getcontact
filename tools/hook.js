Java.perform(function () {
  setTimeout(function () {
    var target = 'o.EmailVerifyScreenKtEmailVerifyScreen312112';
    var loaders = Java.enumerateClassLoadersSync();
    for (var i = 0; i < loaders.length; i++) {
      var C = null;
      try { C = Java.ClassFactory.get(loaders[i]).use(target); } catch (e) { continue; }
      console.log('[FOUND] loader#' + i);
      ['ContactPickerHandlerKtContactPickerHandler21', 'a0'].forEach(function (m) {
        C[m].overloads.forEach(function (ov, idx) {
          var at = ov.argumentTypes.map(function (t) { return t.className; });
          if (at.length === 0 || at[at.length - 1] !== 'o.shExternalSyntheticLambda0') return;
          ov.implementation = function () {
            var ret = ov.apply(this, arguments);
            try {
              var s = String(ret);
              if (s.indexOf('sharedKey') >= 0 || s.indexOf('privateKey') >= 0) {
                console.log('[TRIPLE] ' + m + '#' + idx + ' ' + s);
              }
            } catch (e) {}
            return ret;
          };
        });
      });
      break;
    }
  }, 6000);
});
