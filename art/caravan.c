// The Caravan by the road: the picture at the top of the window. Painted by Mosslight's own painter (render/world.h
// says what there is), in the light of every hour. art/paint.sh does it.
// x goes right, y up, z away from the eye. The left third stays quiet, because the window writes its name there.
#include "props.h"

static const v3 GREEN = {.16f, .42f, .36f}, CREAM = {.95f, .87f, .70f}, RED = {.78f, .22f, .17f}, BRASS = {.95f, .72f, .32f};
static const float WX = 4.1f, WZ = 3.2f;   // where the wagon stands

static float ground(float x, float z) {
  float hills = 1.6f * sst(9, 26, z) * fbm2(x * .09f, z * .09f + 3, 3);
  return .16f * fbm2(x * .3f, z * .3f, 3) - .08f + hills;
}
static float road(float x, float z) { return fabsf(z + .35f - .35f * sinf(x * .24f + .6f) - .008f * x * x); }
static int woods(float x, float z) { return z > 15 && z < 48 && fabsf(x + 3.2f - .18f * (z - 15)) > 3.4f && h2(x * 3, z * 5) > .2f; }

// a wheel that faces the eye
static void wheel(Hit*o, v3 p, float R) {
  AWAY(len(p) - R * 1.2f, .4f);
  float r = hypotf(p.x, p.y), a = atan2f(p.y, p.x), n = 10, k = 6.2832f / n;
  float side = (fr(a / k + .5f) - .5f) * k * r;
  un(o, mx(fabsf(r - R * .90f) - R * .085f, fabsf(p.z) - .085f) - .012f, PLANK, RED, V(a * 2, r, a * 2));
  un(o, mx(fabsf(r - R) - .035f, fabsf(p.z) - .10f), METAL, RGB(0x4a4c58), p);
  un(o, mx(mx(fabsf(side) - .050f + .012f * r / R, fabsf(p.z) - .05f), r - R * .86f) * .9f, PLANK, CREAM, V(r, side, r));
  un(o, mx(r - R * .20f, fabsf(p.z) - .16f) - .02f, PLANK, RED, p);
  un(o, sph(V(p.x, p.y, p.z + .17f), R * .10f), GOLD, BRASS, p);
}

// something small on a shelf: a flask, a jar, a box, a book, by turns
static void trinket(Hit*o, v3 p, int k) {
  static const unsigned C[6] = {0x58c8b0, 0xe07a4a, 0x8a6ad8, 0xe8c04a, 0xc84a5a, 0x5a9ae0};
  v3 c = RGB(C[(k * 5 + k / 6) % 6]);
  switch (k % 4) {
    case 0: un(o, smin(sph(V(p.x, p.y - .09f, p.z), .092f), cyl(V(p.x, p.y - .22f, p.z), .028f, .07f), .04f), CRYSTAL, c, p); un(o, cyl(V(p.x, p.y - .30f, p.z), .036f, .022f), PLANK, RGB(0x8a5a34), p); break;
    case 1: un(o, cyl(V(p.x, p.y - .11f, p.z), .075f, .11f) - .01f, PLAIN, c, p); un(o, cyl(V(p.x, p.y - .235f, p.z), .085f, .02f), GOLD, BRASS, p); break;
    case 2: un(o, bx(V(p.x, p.y - .085f, p.z), .115f, .085f, .09f, .012f), PLANK, RGB(0xa8743e), mul(p, 3)); un(o, bx(V(p.x, p.y - .085f, p.z), .022f, .09f, .095f, .005f), GOLD, BRASS, p); break;
    default: for (int i = 0; i < 3; i++) un(o, bx(V(p.x + .075f - i * .072f, p.y - .13f - .012f * (i & 1), p.z), .030f, .13f + .012f * (i & 1), .085f, .008f), CLOTH, RGB(C[(k + i * 2) % 6]), p);
  }
}

static void wagon(Hit*o, v3 p) {
  AWAY(box(V(p.x, p.y - 2.1f, p.z), 3.5f, 2.6f, 2.2f), .8f);
  float X = fabsf(p.x);
  // the floor it stands on, the shaft it is drawn by, and the wheels
  un(o, bx(V(p.x, p.y - 1.05f, p.z), 2.35f, .10f, 1.05f, .03f), PLANK, RGB(0x6a4430), V(p.z * 2, p.x, p.z * 2));
  un(o, cap(p, V(-2.3f, 1.0f, -.25f), V(-3.9f, .16f, -.55f), .07f, .05f), PLANK, RGB(0x7a5036), p);
  wheel(o, V(p.x + 1.55f, p.y - .66f, p.z + 1.12f), .70f);
  wheel(o, V(p.x - 1.45f, p.y - .84f, p.z + 1.12f), .88f);

  // walls that lean out a little, with an opening in the one we see
  float lean = .13f * (p.y - 1.15f), hw = 2.12f + lean * .6f, hd = .92f + lean;
  v3 q = V(p.x, p.y - 2.05f, p.z);
  float body = mx(mx(X - hw, fabsf(p.z) - hd), fabsf(q.y) - .92f) * .97f;
  v3 h = V(p.x - .30f, p.y - 2.20f, p.z);                                   // the hatch
  float hole = mx(mx(fabsf(h.x) - 1.12f, fabsf(h.y) - .50f), h.z + .10f);
  int batten = fabsf(fr(p.x / .30f) - .5f) > .44f;
  un(o, mx(body, -hole), PLANK, batten ? mul(GREEN, .72f) : GREEN, V(p.y * .9f, p.x * 1.25f, p.y));
  // inside: a glowing back wall, two shelves, and what lies on them
  if (hole < .35f) {
    un(o, mx(box(V(h.x, h.y, h.z + .06f), 1.12f, .50f, .10f), -1), GLOW, mul(RGB(0xffb860), .80f), p);
    for (int s = 0; s < 2; s++) {
      float y = h.y + .46f - s * .47f;
      un(o, bx(V(h.x, y, h.z + .46f), 1.10f, .025f, .34f, .008f), PLANK, RGB(0x8a5634), V(p.z * 3, p.x, p.z * 3));
      float i = clampf(roundf(h.x / .27f), -3, 3);
      trinket(o, V(h.x - i * .27f, y - .03f, h.z + .56f), (int)i + 3 + s * 7);
    }
  }
  // its frame in brass-yellow wood, the corner posts, and a rail under the eaves
  float f = mx(mx(fabsf(h.x) - 1.22f, fabsf(h.y) - .60f), fabsf(p.z + hd) - .06f);
  un(o, mx(f, -mx(fabsf(h.x) - 1.12f, fabsf(h.y) - .50f)), PLANK, RGB(0xe0a848), V(p.x, p.y, p.x));
  un(o, bx(V(X - hw + .03f, q.y, fabsf(p.z) - hd + .03f), .085f, .93f, .085f, .02f), PLANK, RGB(0xe0a848), p);
  un(o, bx(V(p.x, q.y - .90f, fabsf(p.z) - hd - .10f), hw + .10f, .075f, .05f, .02f), PLANK, RGB(0xe0a848), V(p.y, p.x, p.y));
  un(o, bx(V(p.x, q.y + .90f, fabsf(p.z) - hd + .02f), hw, .075f, .06f, .02f), PLANK, RED, V(p.y, p.x, p.y));
  // a painted rose beside the hatch, in a round frame
  v3 r = V(p.x + 1.50f, p.y - 2.15f, p.z + hd + .01f);
  float rr = hypotf(r.x, r.y), ra = atan2f(r.y, r.x);
  un(o, mx(rr - .27f, fabsf(r.z) - .03f), PLAIN, CREAM, p);
  un(o, mx(fabsf(rr - .29f) - .035f, fabsf(r.z) - .05f), GOLD, BRASS, p);
  un(o, mx(rr - .10f - .10f * fabsf(cosf(ra * 2.5f)), fabsf(r.z) - .05f) * .7f, PLAIN, RED, p);
  un(o, mx(rr - .06f, fabsf(r.z) - .065f), GOLD, BRASS, p);
  // the counter, and the awning over it
  un(o, bx(V(h.x, h.y + .66f, p.z + hd + .24f), 1.36f, .045f, .27f, .02f), PLANK, RGB(0xc08a50), V(p.z * 2, p.x, p.z * 2));
  for (int s = -1; s < 2; s += 2) un(o, cap(V(h.x - s * 1.15f, h.y, p.z + hd), V(0, .62f * -1, -.42f), V(0, -.98f, 0), .035f, .035f), PLANK, RGB(0xe0a848), p);
  float out = -(p.z + hd), drop = h.y - .86f + out * .46f;
  float cloth = mx(mx(fabsf(drop) - .030f, fabsf(h.x) - 1.50f), mx(out - 1.02f, -out - .02f));
  float edge = mx(mx(fabsf(out - 1.0f) - .028f, fabsf(h.x) - 1.50f), mx(h.y - .42f, .21f + .075f * fabsf(sinf(h.x * 3.1416f / .3f)) - h.y));
  int stripe = (int)floorf(h.x / .30f + 40) & 1;
  un(o, mn(cloth, edge) * .85f, CLOTH, stripe ? CREAM : RED, p);
  for (int s = -1; s < 2; s += 2) un(o, cap(V(h.x - s * 1.46f, h.y, p.z + hd), V(0, .40f, -1.0f), V(0, -.60f, -.03f), .026f, .026f), METAL, RGB(0x5a4a44), p);

  // the bowed roof, with a brass lip, and the stove's chimney
  float R = 1.62f, ry_ = p.y - 2.02f, arc = hypotf(p.z, ry_) - R;
  un(o, mx(mx(fabsf(arc) - .065f, X - 2.48f), 2.93f - p.y) * .95f, TILES, RGB(0xb8583c), V(p.x * 1.3f, atan2f(p.z, ry_) * 2.1f, p.x));
  un(o, mx(mx(fabsf(arc - .02f) - .085f, fabsf(X - 2.46f) - .055f), 2.93f - p.y) * .95f, GOLD, BRASS, p);
  un(o, mx(mx(arc, X - hw - .02f), 2.9f - p.y), PLANK, mul(GREEN, .85f), V(p.y, p.z, p.y));
  un(o, cyl(V(p.x + 1.45f, p.y - 3.80f, p.z - .35f), .10f, .52f), METAL, RGB(0x4a4650), p);
  un(o, cone(V(p.x + 1.45f, p.y - 4.42f, p.z - .35f), .22f, .03f, .10f), METAL, RGB(0x5a5660), p);
  // steps to the door at its left end
  for (int i = 0; i < 3; i++) un(o, bx(V(p.x + 2.55f + i * .24f, p.y - .86f + i * .29f, p.z - .30f), .16f, .035f, .36f, .01f), PLANK, RGB(0x9a6a40), V(p.z, p.x, p.z));
  // lanterns under the eaves
  for (int s = -1; s < 2; s += 2) { v3 l = V(p.x - s * 2.36f, p.y - 2.44f, p.z + 1.12f); lantern(o, l, .34f, RGB(0xffd27a)); un(o, cap(l, V(0, .26f, 0), V(0, .52f, .1f), .018f, .018f), METAL, RGB(0x4a4038), p); }
}

// asleep, curled up: a round back, the head on its paws, and the tail around the front
static void cat(Hit*o, v3 p, v3 c) {
  AWAY(len(p) - .75f, .3f);
  float bands = sinf(p.x * 26 + 3 * p.z) > .55f && p.y > .16f && p.x < .12f;
  un(o, smin(ellip(V(p.x + .05f, p.y - .17f, p.z - .03f), .31f, .19f, .23f), ellip(V(p.x + .22f, p.y - .15f, p.z - .02f), .17f, .17f, .20f), .08f), PLAIN, bands ? mul(c, .70f) : c, p);
  v3 h = V(p.x - .27f, p.y - .155f, p.z + .13f);
  un(o, ellip(h, .150f, .125f, .130f), PLAIN, c, p);
  un(o, ellip(V(h.x - .02f, h.y + .045f, h.z + .105f), .065f, .045f, .05f), PLAIN, CREAM, p);
  un(o, sph(V(h.x - .02f, h.y + .018f, h.z + .158f), .018f), PLAIN, RGB(0xd87a7a), p);
  for (int i = -1; i < 2; i += 2) {
    un(o, cap(h, V(i * .085f, .07f, .0f), V(i * .115f, .185f, .01f), .055f, .008f), PLAIN, mul(c, .86f), p);
    un(o, cap(h, V(i * .045f - .02f, .008f, -.122f), V(i * .100f - .02f, .012f, -.100f), .010f, .008f), PLAIN, RGB(0x3a2620), p);   // closed eyes
  }
  un(o, mn(cap(p, V(-.34f, .07f, -.02f), V(-.16f, .055f, -.25f), .055f, .055f), cap(p, V(-.16f, .055f, -.25f), V(.10f, .055f, -.27f), .055f, .035f)), PLAIN, mul(c, .78f), p);
}

static void pot(Hit*o, v3 p, float s, v3 c) {
  AWAY(len(p) - s * 1.5f, .3f); p = mul(p, 1 / s);
  float r = hypotf(p.x, p.z), w = .46f * sqrtf(mx(.05f, 1 - powf((p.y - .5f) / .62f, 2))) ;
  un(o, mx(r - mx(w, .24f), fabsf(p.y - .5f) - .55f) * s * .7f, PLAIN, fabsf(p.y - .55f) < .09f ? CREAM : c, p);
  un(o, torus(V(p.x, p.y - 1.05f, p.z), .25f, .05f) * s, PLAIN, c, p);
}

// little flags on a line between two points
static void flags(Hit*o, v3 p, v3 a, v3 b, float dip, int n) {
  v3 d = sub(b, a); float t = sat(dot(sub(p, a), d) / dot(d, d)); v3 m = add(a, mul(d, t)); m.y -= dip * 4 * t * (1 - t);
  float e = hypotf(hypotf(p.x - m.x, p.z - m.z), p.y - m.y); if (e > .9f) { o->d = mn(o->d, e - .5f); return; }
  un(o, e - .014f, CLOTH, RGB(0x6a5040), p);
  static const unsigned C[4] = {0xd84a3a, 0xf0c04a, 0x4aa89a, 0xf4e6c4};
  float i = clampf(floorf(t * n), 0, n - 1), L_ = len(d) / n, x = (t * n - i - .5f) * L_, y = m.y - p.y;
  un(o, mx(mx(fabsf(x) - .13f + y * .42f, mx(-y, y - .31f)), hypotf(p.x - m.x, p.z - m.z) - .018f) * .7f, CLOTH, RGB(C[(int)i & 3]), p);
}

static void map(v3 p, Hit*o) {
  float way = road(p.x, p.z) + .5f * (n2(p.x * 1.7f, p.z * 1.7f) - .5f); int path = way < .92f;
  un(o, (p.y > 9 ? p.y - 7 : p.y - ground(p.x, p.z) + (path ? .05f : 0)) * .7f, path ? PATH : GRASS, path ? RGB(0xb89468) : RGB(0x7fae48), p);
  firs(o, p, ground, woods, 3.4f, 5.4f, 1.7f, 4, RGB(0x3a7a58));
  tree(o, AT(-9.6f, ground(-9.6f, 5.2f), 5.2f), 2.5f, 1.7f, 5, RGB(0x6a9a3c), RGB(0x6a4c34));
  tree(o, AT(10.3f, ground(10.3f, 6.0f), 6.0f), 2.7f, 1.9f, 9, RGB(0xc8883a), RGB(0x6a4c34));
  wagon(o, AT(WX, 0, WZ));

  // what did not fit on the shelves
  v3 rug = AT(7.55f, ground(7.4f, 1.2f) + .02f, 1.0f); rug = ry(rug, -.18f);
  un(o, bx(rug, 1.0f, .02f, .62f, .01f), CLOTH, fabsf(rug.x) > .86f || fabsf(rug.z) > .50f ? RGB(0xe8c060) : fabsf(rug.x) + fabsf(rug.z) * 1.2f < .42f ? RGB(0xe8c060) : RGB(0x8a3050), rug);
  chest(o, ry(AT(7.55f, .08f, 1.25f), .22f), .50f, 1);
  pot(o, AT(8.45f, .02f, 1.55f), .62f, RGB(0x4a78b0)); pot(o, AT(8.85f, .02f, 1.0f), .42f, RGB(0xc86a3a));
  crate(o, ry(AT(1.15f, .40f, 1.35f), .25f), .40f); crate(o, ry(AT(.35f, .33f, 1.75f), -.3f), .32f); barrel(o, AT(-.45f, .42f, 1.55f), .58f);
  cat(o, ry(AT(1.12f, .81f, 1.32f), .12f), RGB(0xe8944a));
  // a signpost where the road bends, and flags from the wagon to it
  signpost(o, mul(AT(-1.9f, ground(-1.9f, 1.5f), 1.5f), 1 / 1.12f), 1);
  v3 post = AT(-.75f, 0, 3.3f); un(o, mx(hypotf(post.x, post.z) - .055f, post.y - 3.25f), PLANK, RGB(0x8a5f3c), post); un(o, sph(V(post.x, post.y - 3.30f, post.z), .10f), GOLD, BRASS, post);
  flags(o, p, V(-.75f, 3.2f, 3.3f), V(1.72f, 3.35f, 2.4f), .22f, 7);
}

static void look(void) {
  L.eye = V(0, 2.55f, -10.2f); L.at = V(0, 1.72f, 6); L.fov = 25; L.far = 70; L.grass = .20f; L.lush = 1; L.flowery = .30f; L.lift = 0;
  L.bloom[0] = RGB(0xf6e27a); L.bloom[1] = RGB(0xf4f0e8); L.bloom[2] = RGB(0xc88ae0); L.blooms = 3;
  if (L.phase != NIGHT) { cloud(.9f, .30f, .8f, .13f, 2, .3f); cloud(3.6f, .22f, .7f, .12f, 6, .3f); cloud(2.1f, .16f, .5f, .08f, 9, .4f); } else { L.sunx = 1.1f; L.suny = .24f; }
  v3 a = mix3(RGB(0xa8bcd8), L.fog, .45f), b = mix3(RGB(0x6a86b0), L.fog, .45f);
  ridge(PEAKS, .60f, .44f, .9f, 5, had(a, L.light), had(b, mix3(L.shade, V(1, 1, 1), .35f)), L.fog, .5f);
  ridge(HILLS, .62f, .16f, .8f, 8, had(mix3(RGB(0x7aa86a), L.fog, .3f), L.light), had(mix3(RGB(0x4a7a5a), L.fog, .3f), mix3(L.shade, V(1, 1, 1), .3f)), L.fog, 0);
  v3 w = RGB(0xffb45a);
  lamp(V(WX - 2.36f, 2.40f, WZ - 1.45f), w, 4.2f, 1.0f, 2); lamp(V(WX + 2.36f, 2.40f, WZ - 1.45f), w, 4.2f, 1.0f, 2);
  lamp(V(WX + .3f, 2.2f, WZ - 1.7f), RGB(0xffc070), 3.6f, .9f, 0); lamp(V(7.5f, .8f, .5f), RGB(0xffd070), 1.8f, .6f, 0);
  plant(SMOKE, V(WX - 1.45f, 4.6f, WZ + .35f), .40f, mix3(mul(V(.96f, .97f, 1), mx(.4f, L.light.x * .3f + L.light.y * .6f + L.light.z * .1f)), L.fog, .3f), 3, -2.0f);
  for (int i = 0; i < 26; i++) { float x = -11.5f + 23 * h1(i * 5), z = .8f + 5 * h1(i * 7); if (road(x, z) > 1.3f && !(x > .2f && x < 11 && z < 5)) plant(i % 3 ? TUFT : FERN, V(x, ground(x, z), z), .42f + .25f * h1(i), RGB(0x6a9a40), i, 1); }
}
WORLD(caravan, 0, look, map, 0, 0)
