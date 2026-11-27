// A stamp: the sprite's shape in the stain's colour, premultiplied (the layer keeps colour and coverage).
in highp vec2 vUV;
in vec4 vCol;
uniform sampler2D uAtlas;
layout(location = 0) out vec4 oColor;
void main() {
    vec4 t = texture(uAtlas, vec2(vUV));
    float a = t.a * vCol.a;
    oColor = vec4(t.rgb * vCol.rgb * a, a);
}
