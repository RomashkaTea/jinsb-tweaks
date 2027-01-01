// NewTweak - a starting point for a jinsb tweak.
// The script runs once in SpringBoard when the tweak starts; what it sets up stays.

log("hello from NewTweak on iOS", device.system);

// A class of SpringBoard, a class method, a property, a struct.
const screen = cls("UIScreen").mainScreen();
log("screen", screen.bounds());

// A hook: (self, orig, ...arguments). orig() calls the original with the same arguments.
hook("SBIconView", "setIconLabelAlpha:", (self, orig, alpha) => {
  orig(pref("enabled") ? alpha * Number(pref("amount")) / 100 : alpha);
});

// Settings changed in the app, the tweak's switch, timers.
onPrefs(() => log("settings changed:", pref("amount")));
onSwitch(on => log("switched", on ? "on" : "off"));
after(2, () => log("two seconds later"));

// Helpers available in a jinsb script:
//   cls("Name")                      a class of SpringBoard (null if missing)
//   obj.setAlpha_(0.5)               a message; "_" stands for ":"
//   views("Name")                    views of that class in SpringBoard's windows
//   hook("Name", "selector:", fn)    replace a method; "+Name" for a class method
//   always(class, selector, 0)       make a method return 0/NO/nil; 1 for 1/YES
//   filter(class, selector, n, fmt)  keep matching items of an array argument
//   after(seconds, fn) / every(seconds, fn)
//   pref("key") / onPrefs(fn) / onSwitch(fn)
//   log(...)
// See https://github.com/34306/jinsb/blob/main/source_template/README.md
