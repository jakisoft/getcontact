Java.perform(function () {
  var BI = Java.use('java.math.BigInteger');
  BI.modPow.implementation = function (exp, mod) {
    var r = this.modPow(exp, mod);
    try {
      if (this.toString() === '7' && mod.toString().length < 40) {
        console.log('[SESSION-PRIVATE] ' + exp.toString());
      }
    } catch (e) {}
    return r;
  };
  setTimeout(function () {
    var target = 'o.EmailVerifyScreenKtEmailVerifyScreen312112';
    var loaders = Java.enumerateClassLoadersSync();
    for (var i = 0; i < loaders.length; i++) {
      var C = null;
      try { C = Java.ClassFactory.get(loaders[i]).use(target); } catch (e) { continue; }
      ['ContactPickerHandlerKtContactPickerHandler21', 'a0'].forEach(function (m) {
        C[m].overloads.forEach(function (ov, idx) {
          var at = ov.argumentTypes.map(function (t) { return t.className; });
          if (at.length === 0 || at[at.length - 1] !== 'o.shExternalSyntheticLambda0') return;
          ov.implementation = function () {
            var ret = ov.apply(this, arguments);
            try {
              var s = String(ret);
              var mt = s.match(/"token"\s*:\s*"(dmggi[0-9a-zA-Z]+)"/);
              if (mt) console.log('[SESSION-TOKEN] ' + mt[1]);
            } catch (e) {}
            return ret;
          };
        });
      });
      if (C.ContactPickerHandlerKtContactPickerHandler21.overloads.length) {
        C.ContactPickerHandlerKtContactPickerHandler21.overloads.forEach(function (ov) {
          var at = ov.argumentTypes.map(function (t) { return t.className; });
          if (at.indexOf('o.r8lambdaTLodIF0NNnbKKYFvwrBZwp3q0U') < 0) return;
          ov.implementation = function () {
            var j = 1;
            for (; j < arguments.length; j++) if (arguments[j] !== null && typeof arguments[j] === 'boolean') break;
            var keys = arguments[j - 1];
            var ret = ov.apply(this, arguments);
            try {
              var sk = keys.getSharedKey();
              if (sk) console.log('[SESSION-KEY] ' + sk);
            } catch (e) {}
            return ret;
          };
        });
      }
      break;
    }
  }, 6000);
});
