/* Example for still.c: a lamp-lit desk corner. Shows profiles, soft joins, layered materials and depth. */
static float jar[64][2]; static int jar_n;
static float map(V p, int *m) { float best = 1e9f;
  PUT(p.y, 0);                                                                          /* table */
  PUT(p.z + 5, 1);                                              /* wall: the room is z > -5 */
  V a = sub(p, v(-.9f, 0, 0)); PUTIN(v(-.9f, .85f, 0), 1.1f, turned(a, jar, jar_n, .035f)*.8f, 2);                 /* turned jar */
  V b = turn(sub(p, v(1.1f, .16f, .3f)), 20); PUT(rbox(b, v(.75f, .16f, .5f), .03f), 3);          /* book */
  PUT(rbox(sub(b, v(.03f, 0, .02f)), v(.74f, .12f, .5f), .01f), 4);                                /* pages */
  V c = sub(p, v(1.15f, .62f, .3f)); PUTIN(v(1.15f, .68f, .3f), .45f, join(sphere(c, .3f), capsule(c, v(0,.28f,0), v(.05f,.42f,0), .025f), .06f), 5);  /* fruit */
  PUTIN(v(1.35f, 1.02f, .3f), .25f, leaf(turn(sub(c, v(.2f, .4f, 0)), -25), .17f, .08f, .008f), 6);
  return best; }
static Mat material(int m, V p, V n) { (void)n; Mat q = {{.5f,.5f,.5f}, .6f, 0, 0, 0};
  if (m == 0) { float g = fbm(v(p.x*.7f, 0, p.z*9)); q.color = mix(hex(0x5a3a24), hex(0x9a6a42), g); q.rough = .5f; q.coat = .25f; }
  if (m == 1) q.color = mix(hex(0x40525a), hex(0x4c6068), fbm(mul(p, 1.5f)));
  if (m == 2) { float e = .95f + .08f*sinf(atan2f(p.z, p.x+.9f)*3) + .05f*noise(mul(p, 6)); q = p.y > e ? (Mat){mix(hex(0x2f6f73), hex(0x8fc0b4), noise(mul(p, 3))), .3f, 0, 1, 0} : (Mat){mul(hex(0xb8865a), .8f+.4f*fbm(mul(p, 14))), .9f, 0, 0, 0}; }
  if (m == 3) { q.color = hex(0x8c2f2a); q.rough = .7f; } if (m == 4) q.color = mul(hex(0xeee4cf), .85f+.15f*sinf(p.y*260));
  if (m == 5) { q.color = mix(hex(0xc8501e), hex(0xe8a23a), fbm(mul(p, 4))); q.coat = .5f; } if (m == 6) q.color = hex(0x4f7a35);
  return q; }
static void setup(void) { const float f[][2] = {{0,.03f},{.42f,.03f},{.62f,.5f},{.55f,1.1f},{.27f,1.45f},{.34f,1.65f}}; jar_n = smooth_profile(f, 6, jar);
  cam = v(.3f, 1.7f, 6.4f); target = v(.15f, .72f, 0); fov = 32; lens = .04f; light = v(-3.4f, 4.6f, 3); light_size = 1; light_color = v(3.2f, 2.8f, 2.3f); sky_top = v(.35f,.42f,.5f); sky_low = v(.25f,.24f,.24f); }
