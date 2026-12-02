from pathlib import Path
import re
import sys

java_path = Path(sys.argv[1])
build_path = Path(sys.argv[2])
source = java_path.read_text()
# The archive stores this Java file with escaped line breaks; restore real newlines first.
source = source.replace("\\n", "\n")

replacements = {
    "import com.mojang.blaze3d.systems.RenderSystem;\n": "",
    "import net.fabricmc.fabric.api.client.keybinding.v1.KeyMappingHelper;": "import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;",
    "import net.minecraft.client.gui.GuiGraphics;": "import net.minecraft.client.gui.GuiGraphicsExtractor;",
    "import net.minecraft.client.renderer.MultiBufferSource;": "import net.minecraft.client.renderer.SubmitNodeCollector;",
    "import net.minecraft.client.renderer.RenderType;": "import net.minecraft.client.renderer.rendertype.RenderType;",
    "import net.minecraft.client.renderer.RenderTypes;": "import net.minecraft.client.renderer.rendertype.RenderTypes;",
    "import org.lwjgl.glfw.GLFW;": "import net.minecraft.client.input.MouseButtonEvent;\nimport net.minecraft.client.input.KeyEvent;\nimport net.minecraft.client.input.CharacterEvent;",
    "InputConstants.Type.KEYSYM": "InputConstants.Type.KEYBOARD",
    "GLFW.GLFW_KEY_PAGE_DOWN": "InputConstants.KEY_PAGEDOWN",
    "client.setScreen(new ClickGui())": "client.gui.setScreen(new ClickGui())",
    "g.drawString(font,": "g.text(font,",
    "super.render(g,mx,my,delta)": "super.extractRenderState(g,mx,my,delta)",
}
for before, after in replacements.items():
    source = source.replace(before, after)
source = re.sub(r"\bGuiGraphics\b", "GuiGraphicsExtractor", source)
source = source.replace(
    "import net.minecraft.client.renderer.rendertype.RenderTypes;",
    "import net.minecraft.client.renderer.rendertype.RenderTypes;" + chr(10)
    + "import net.minecraft.client.renderer.rendertype.RenderSetup;" + chr(10)
    + "import net.minecraft.client.renderer.RenderPipelines;" + chr(10)
    + "import net.minecraft.client.renderer.BindGroupLayouts;" + chr(10)
    + "import com.mojang.blaze3d.vertex.DefaultVertexFormat;" + chr(10)
    + "import com.mojang.renderpearl.api.pipeline.BlendFunction;" + chr(10)
    + "import com.mojang.renderpearl.api.pipeline.ColorTargetState;" + chr(10)
    + "import com.mojang.renderpearl.api.pipeline.PrimitiveTopology;" + chr(10)
    + "import com.mojang.renderpearl.api.pipeline.RenderPipeline;" + chr(10)
    + "import java.util.Optional;"
)

source = source.replace(
    "(!STORAGE.enabled && !SPAWNERS.enabled)",
    "(!STORAGE.enabled && !SPAWNERS.enabled && !CUSTOM_BLOCKS.enabled)"
)

# Reduce the expensive world scan: scan only when the player moves or once per second.
source = source.replace(
    "    private static int tick;",
    "    private static int tick;" + chr(10) + "    private static BlockPos lastScanOrigin = null;" + chr(10) + "    private static int lastScanTick = -100;"
)
source = source.replace(
    "    private static int lastScanTick = -100;",
    "    private static int lastScanTick = -100;" + chr(10)
    + "    private static final RenderPipeline.Snippet BOSH_LINES_SNIPPET = RenderPipeline.builder()"
    + chr(10) + "            .withBindGroupLayout(BindGroupLayouts.GLOBALS)"
    + chr(10) + "            .withBindGroupLayout(BindGroupLayouts.PROJECTION)"
    + chr(10) + "            .withBindGroupLayout(BindGroupLayouts.DYNAMIC_TRANSFORMS)"
    + chr(10) + "            .withBindGroupLayout(BindGroupLayouts.FOG)"
    + chr(10) + "            .withVertexShader(\"core/rendertype_lines\")"
    + chr(10) + "            .withFragmentShader(\"core/rendertype_lines\")"
    + chr(10) + "            .withColorTargetState(new ColorTargetState(BlendFunction.TRANSLUCENT))"
    + chr(10) + "            .withCull(false)"
    + chr(10) + "            .withVertexBinding(0, DefaultVertexFormat.POSITION_COLOR_NORMAL_LINE_WIDTH)"
    + chr(10) + "            .withPrimitiveTopology(PrimitiveTopology.LINES)"
    + chr(10) + "            .buildSnippet();"
    + chr(10) + "    private static final RenderPipeline THROUGH_WALLS_LINES = RenderPipelines.register("
    + chr(10) + "            RenderPipeline.builder(BOSH_LINES_SNIPPET)"
    + chr(10) + "                    .withLocation(Identifier.fromNamespaceAndPath(MOD_ID, \"pipeline/lines_through_walls\"))"
    + chr(10) + "                    .withDepthStencilState(Optional.empty())"
    + chr(10) + "                    .build()"
    + chr(10) + "    );"
    + chr(10) + "    private static final RenderType THROUGH_WALLS_LINE_TYPE = RenderType.create("
    + chr(10) + "            \"boshhack:lines_through_walls\","
    + chr(10) + "            RenderSetup.builder(THROUGH_WALLS_LINES).createRenderSetup()"
    + chr(10) + "    );"
)
source = source.replace(
    "            if ((tick & 3) == 0) scan(client);",
    "            if (client.player != null && (lastScanOrigin == null || lastScanOrigin.distSqr(client.player.blockPosition()) >= 4 || tick - lastScanTick >= 20)) scan(client);"
)
source = source.replace(
    "        if (mc.level == null || mc.player == null || (!STORAGE.enabled && !SPAWNERS.enabled)) {",
    "        if (mc.level == null || mc.player == null || (!STORAGE.enabled && !SPAWNERS.enabled && !CUSTOM_BLOCKS.enabled)) {"
)
source = source.replace(
    "        BlockPos origin = mc.player.blockPosition();\\n        Set<BlockPos> next = new HashSet<>();",
    "        BlockPos origin = mc.player.blockPosition();\\n        lastScanOrigin = origin.immutable();\\n        lastScanTick = tick;\\n        Set<BlockPos> next = new HashSet<>();"
)
source = source.replace(
    "        for (BlockPos p : BlockPos.betweenClosed(origin.offset(-r, -r, -r), origin.offset(r, r, r))) {\\n            Block block = mc.level.getBlockState(p).getBlock();",
    "        int radiusSquared = r * r;\\n        for (BlockPos p : BlockPos.betweenClosed(origin.offset(-r, -r, -r), origin.offset(r, r, r))) {\\n            if (p.distSqr(origin) > radiusSquared) continue;\\n            Block block = mc.level.getBlockState(p).getBlock();"
)

render_start = source.index("    private static void renderHighlights(")
render_end = source.index("    public enum Mode", render_start)
render_block = '''    private static void renderHighlights(net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderContext ctx) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || mc.player == null || FOUND.isEmpty()) return;

        PoseStack pose = ctx.poseStack();
        Vec3 cam = ctx.levelState().cameraRenderState.pos;
        SubmitNodeCollector submits = ctx.submitNodeCollector();
        pose.pushPose();
        pose.translate(-cam.x, -cam.y, -cam.z);

        for (BlockPos pos : FOUND) {
            Block block = mc.level.getBlockState(pos).getBlock();
            Module module = block == Blocks.SPAWNER && SPAWNERS.matches(block)
                    ? SPAWNERS
                    : (CUSTOM_BLOCKS.enabled && CUSTOM_BLOCKS.matches(block) ? CUSTOM_BLOCKS : STORAGE);
            if (!module.enabled || pos.distSqr(mc.player.blockPosition()) > module.range * module.range) continue;
            if (!module.matches(block)) continue;

            float pulse = module.animation
                    ? 0.82f + 0.18f * (float) ((Math.sin((tick + pos.asLong() % 37) * module.pulseSpeed * 0.06) + 1.0) * 0.5)
                    : 1.0f;
            int outlineColor = withOpacity(module.color, module.opacity / 100.0f * pulse);
            int fillColor = withOpacity(module.color, module.fillOpacity / 100.0f);
            float x = pos.getX(), y = pos.getY(), z = pos.getZ();

            if (module.mode == Mode.FILL || module.mode == Mode.OUTLINE_FILL) {
                submits.submitCustomGeometry(pose, RenderTypes.debugFilledBox(),
                        (entry, buffer) -> box(buffer, entry, x, y, z, x + 1, y + 1, z + 1, fillColor));
            }
            if (module.mode == Mode.OUTLINE || module.mode == Mode.OUTLINE_FILL || module.mode == Mode.GLOW) {
                RenderType lineType = module.throughWalls ? THROUGH_WALLS_LINE_TYPE : RenderTypes.lines();
                submits.submitCustomGeometry(pose, lineType,
                        (entry, buffer) -> boxLines(buffer, entry, x, y, z, x + 1, y + 1, z + 1, outlineColor, module.lineWidth));
                if (module.mode == Mode.GLOW) {
                    submits.submitCustomGeometry(pose, lineType,
                            (entry, buffer) -> boxLines(buffer, entry, x - .025f, y - .025f, z - .025f,
                                    x + 1.025f, y + 1.025f, z + 1.025f, withOpacity(module.color, module.opacity / 300.0f), module.lineWidth + 2.0f));
                }
            }
        }

        pose.popPose();
    }

    private static int withOpacity(int argb, float opacity) {
        int alpha = Math.max(0, Math.min(255, Math.round(((argb >>> 24) & 0xFF) * Math.max(0.0f, Math.min(1.0f, opacity)))));
        return (argb & 0x00FFFFFF) | (alpha << 24);
    }

    private static void boxLines(VertexConsumer v, PoseStack.Pose pose,
                                 float x1, float y1, float z1, float x2, float y2, float z2,
                                 int color, float width) {
        line(v, pose, x1,y1,z1, x2,y1,z1, color,width); line(v,pose,x2,y1,z1,x2,y1,z2,color,width);
        line(v, pose, x2,y1,z2, x1,y1,z2, color,width); line(v,pose,x1,y1,z2,x1,y1,z1,color,width);
        line(v, pose, x1,y2,z1, x2,y2,z1, color,width); line(v,pose,x2,y2,z1,x2,y2,z2,color,width);
        line(v, pose, x2,y2,z2, x1,y2,z2, color,width); line(v,pose,x1,y2,z2,x1,y2,z1,color,width);
        line(v, pose, x1,y1,z1, x1,y2,z1, color,width); line(v,pose,x2,y1,z1,x2,y2,z1,color,width);
        line(v, pose, x2,y1,z2, x2,y2,z2, color,width); line(v,pose,x1,y1,z2,x1,y2,z2,color,width);
    }

    private static void line(VertexConsumer v, PoseStack.Pose pose,
                             float x1,float y1,float z1,float x2,float y2,float z2,int color,float width) {
        float nx=x2-x1, ny=y2-y1, nz=z2-z1;
        v.addVertex(pose, x1,y1,z1).setColor(color).setNormal(pose,nx,ny,nz).setLineWidth(width);
        v.addVertex(pose, x2,y2,z2).setColor(color).setNormal(pose,nx,ny,nz).setLineWidth(width);
    }

    private static void box(VertexConsumer v, PoseStack.Pose pose,
                            float x1,float y1,float z1,float x2,float y2,float z2,int color) {
        face(v,pose,x1,y1,z1,x2,y1,z2,color); face(v,pose,x1,y2,z1,x2,y2,z2,color);
        face(v,pose,x1,y1,z1,x2,y2,z1,color); face(v,pose,x1,y1,z2,x2,y2,z2,color);
        face(v,pose,x1,y1,z1,x1,y2,z2,color); face(v,pose,x2,y1,z1,x2,y2,z2,color);
    }

    private static void face(VertexConsumer v, PoseStack.Pose pose,
                             float x1,float y1,float z1,float x2,float y2,float z2,int color) {
        float minX=Math.min(x1,x2), maxX=Math.max(x1,x2), minY=Math.min(y1,y2), maxY=Math.max(y1,y2), minZ=Math.min(z1,z2), maxZ=Math.max(z1,z2);
        v.addVertex(pose,minX,minY,minZ).setColor(color);
        v.addVertex(pose,maxX,minY,maxZ).setColor(color);
        v.addVertex(pose,maxX,maxY,maxZ).setColor(color);
        v.addVertex(pose,minX,maxY,minZ).setColor(color);
    }

'''
source = source[:render_start] + render_block + source[render_end:]
source = source.replace(
    "        @Override public void render(GuiGraphicsExtractor g, int mx, int my, float delta) {",
    "        @Override public void extractRenderState(GuiGraphicsExtractor g, int mx, int my, float delta) {"
)

click_start = source.index("        @Override public boolean mouseClicked(")
click_end = source.index("        private void handleAppearanceClick", click_start)
click_block = '''        @Override public boolean mouseClicked(MouseButtonEvent event, boolean doubleClick) {
            double mx = event.x(), my = event.y();
            if (event.button() != 1) return super.mouseClicked(event, doubleClick);
            if(mx>=panelX+240&&mx<=panelX+325&&my>=panelY+8&&my<=panelY+40){tab=0;settings=false;return true;}
            if(mx>=panelX+325&&mx<=panelX+420&&my>=panelY+8&&my<=panelY+40){tab=1;settings=false;return true;}
            if(mx>=panelX+420&&mx<=panelX+545&&my>=panelY+8&&my<=panelY+40){tab=2;settings=false;return true;}
            if (tab == 2) { handleAppearanceClick(mx, my); return true; }
            if(mx>=panelX+20&&mx<=panelX+145&&my>=panelY+140&&my<=panelY+175){selected=STORAGE;settings=true;return true;}
            if(mx>=panelX+20&&mx<=panelX+145&&my>=panelY+180&&my<=panelY+215){selected=SPAWNERS;settings=true;return true;}
            if(mx>=panelX+20&&mx<=panelX+145&&my>=panelY+220&&my<=panelY+255){selected=CUSTOM_BLOCKS;settings=true;return true;}
            if(!settings && tab==0){
                if(clickCard(STORAGE,mx,my,panelY+130)) return true;
                if(clickCard(SPAWNERS,mx,my,panelY+215)) return true;
                if(clickCard(CUSTOM_BLOCKS,mx,my,panelY+300)) return true;
            } else if(settings){ handleSettingClick(mx,my); }
            return super.mouseClicked(event, doubleClick);
        }

'''
source = source[:click_start] + click_block + source[click_end:]

for before, after in [
    ("clickSlider(my,y+90,100,0,100,", "clickSlider(mx,my,y+90,0,100,"),
    ("clickSlider(my,y+126,100,0,100,", "clickSlider(mx,my,y+126,0,100,"),
    ("clickSlider(my,y+162,100,8,32,", "clickSlider(mx,my,y+162,8,32,"),
    ("clickSlider(my,y+198,100,5,60,", "clickSlider(mx,my,y+198,5,60,"),
    ("clickSlider(my,y+234,100,1,40,", "clickSlider(mx,my,y+234,1,40,"),
]:
    source = source.replace(before, after)

source = source.replace(
    "private boolean clickSlider(double my,int y,int ignored,int min,int max,java.util.function.IntConsumer set){ if(my>=y&&my<=y+26){ int sx=panelX+430; int value=(int)Math.round(min+(max-min)*Math.max(0,Math.min(1,(mouseX-sx)/250.0))); set.accept(value); saveConfig(); return true;} return false; }",
    "private boolean clickSlider(double mx,double my,int y,int min,int max,java.util.function.IntConsumer set){ if(my>=y&&my<=y+26){ int sx=panelX+430; int value=(int)Math.round(min+(max-min)*Math.max(0,Math.min(1,(mx-sx)/250.0))); set.accept(value); saveConfig(); return true;} return false; }"
)

drag_start = source.index("        @Override public boolean mouseDragged(")
pause_start = source.index("        @Override public boolean isPauseScreen()", drag_start)
input_block = '''        @Override public boolean mouseDragged(MouseButtonEvent event, double dx, double dy) {
            if (event.button() == 1 && settings) { handleSettingClick(event.x(), event.y()); return true; }
            return super.mouseDragged(event, dx, dy);
        }

        @Override public boolean charTyped(CharacterEvent event) {
            String typed = event.codepointAsString();
            if (editingBlockIds && !typed.isEmpty() && typed.codePoints().noneMatch(Character::isISOControl)
                    && customBlockIds.length() + typed.length() <= 240) {
                customBlockIds += typed;
                return true;
            }
            return super.charTyped(event);
        }

        @Override public boolean keyPressed(KeyEvent event) {
            if (editingBlockIds) {
                if (event.isConfirmation() || event.isEscape()) { editingBlockIds = false; saveConfig(); return true; }
                if (event.key() == InputConstants.KEY_BACKSPACE && !customBlockIds.isEmpty()) {
                    customBlockIds = customBlockIds.substring(0, customBlockIds.length() - 1);
                    saveConfig();
                    return true;
                }
                if (event.isPaste()) return true;
            }
            if (event.isEscape() && settings) { settings = false; editingBlockIds = false; return true; }
            return super.keyPressed(event);
        }
'''
source = source[:drag_start] + input_block + source[pause_start:]

source = source.replace(
    "            if (selected != CUSTOM_BLOCKS && my>=y+408 && my<=y+440 && mx>=x+390 && mx<=x+650) { playerEsp=!playerEsp; saveConfig(); return; }\n",
    ""
)
source = source.replace(
    "            if (selected != CUSTOM_BLOCKS && my>=y+474 && my<=y+505 && mx>=x+390) { playerRange=Math.max(8,Math.min(256,playerRange+(mx>x+515?16:-16))); saveConfig(); return; }\n",
    ""
)

# Remove an orphaned GUI click handler: playerNames is not a declared setting.
source = "\n".join(line for line in source.splitlines() if "playerNames=!playerNames" not in line) + "\n"


# BoshHack finder upgrades: 200-block scan distance and category-specific colors.
source = source.replace("int r = Math.min(range, 32);", "int r = Math.min(range, 200);")
source = source.replace("slider(g,\"Range\",selected.range,8,32,", "slider(g,\"Range\",selected.range,8,200,")
source = source.replace("clamp(parseInt(p.getProperty(k+\".range\"), m.range), 8, 32)", "clamp(parseInt(p.getProperty(k+\".range\"), m.range), 8, 200)")
source = source.replace("if (b == Blocks.CHEST) return chests;", "if (b == Blocks.CHEST) return chests;\n            if (b == Blocks.ENDER_CHEST) return true;")
source = source.replace("if (b instanceof ShulkerBoxBlock) return shulkers;", "if (b instanceof ShulkerBoxBlock) return shulkers;\n            if (b == Blocks.CRAFTING_TABLE || b == Blocks.FURNACE || b == Blocks.BLAST_FURNACE || b == Blocks.SMOKER || b == Blocks.ANVIL || b == Blocks.CHIPPED_ANVIL || b == Blocks.DAMAGED_ANVIL || b == Blocks.ENCHANTING_TABLE || b == Blocks.GRINDSTONE || b == Blocks.SMITHING_TABLE || b == Blocks.STONECUTTER || b == Blocks.LOOM || b == Blocks.CARTOGRAPHY_TABLE || b == Blocks.FLETCHING_TABLE || b == Blocks.BREWING_STAND) return true;")
source = source.replace("int outlineColor = withOpacity(module.color, module.opacity / 100.0f * pulse);\n            int fillColor = withOpacity(module.color, module.fillOpacity / 100.0f);", "int baseColor = highlightColor(block, module.color);\n            int outlineColor = withOpacity(baseColor, module.opacity / 100.0f * pulse);\n            int fillColor = withOpacity(baseColor, module.fillOpacity / 100.0f);")
source = source.replace("    private static int withOpacity(int argb, float opacity) {", """    private static int highlightColor(Block block, int fallback) {
        if (block == Blocks.ENDER_CHEST) return 0xFFFFD52E;
        if (block instanceof ShulkerBoxBlock) return 0xFFFF4545;
        if (block == Blocks.CHEST || block == Blocks.TRAPPED_CHEST) return 0xFF3995FF;
        if (block == Blocks.CRAFTING_TABLE || block == Blocks.FURNACE || block == Blocks.BLAST_FURNACE || block == Blocks.SMOKER || block == Blocks.ANVIL || block == Blocks.CHIPPED_ANVIL || block == Blocks.DAMAGED_ANVIL || block == Blocks.ENCHANTING_TABLE || block == Blocks.GRINDSTONE || block == Blocks.SMITHING_TABLE || block == Blocks.STONECUTTER || block == Blocks.LOOM || block == Blocks.CARTOGRAPHY_TABLE || block == Blocks.FLETCHING_TABLE || block == Blocks.BREWING_STAND) return 0xFF36D66B;
        return fallback;
    }

    private static int withOpacity(int argb, float opacity) {""")



# Avoid synchronous config-file writes on every slider drag event. Save dirty settings
# at most once per second on the client tick thread.
source = source.replace(
    "    private static int lastScanTick = -100;",
    "    private static int lastScanTick = -100;" + chr(10)
    + "    private static boolean configDirty = false;" + chr(10)
    + "    private static int lastConfigSaveTick = 0;"
)
source = source.replace(
    "            tick++;",
    "            tick++;" + chr(10) + "            flushConfigIfNeeded();"
)
source = source.replace(
    "    private static void saveConfig() { Config.save(); }",
    """    private static void saveConfig() { configDirty = true; }
    private static void flushConfigIfNeeded() {
        if (configDirty && tick - lastConfigSaveTick >= 20) {
            Config.save();
            configDirty = false;
            lastConfigSaveTick = tick;
        }
    }"""
)

# Replace the cubic block-by-block scan with Minecraft 26.3's palette-aware chunk search.
# ChunkAccess.findBlocks skips sections whose palettes cannot contain a target block.
scan_start = source.index("    private static void scan(Minecraft mc) {")
scan_end = source.index("    private static void renderHighlights(", scan_start)
scan_block = """    private static void scan(Minecraft mc) {
        if (mc.level == null || mc.player == null
                || (!STORAGE.enabled && !SPAWNERS.enabled && !CUSTOM_BLOCKS.enabled)) {
            FOUND.clear();
            return;
        }

        int range = 0;
        if (STORAGE.enabled) range = Math.max(range, STORAGE.range);
        if (SPAWNERS.enabled) range = Math.max(range, SPAWNERS.range);
        if (CUSTOM_BLOCKS.enabled) range = Math.max(range, CUSTOM_BLOCKS.range);
        if (range <= 0) {
            FOUND.clear();
            return;
        }

        BlockPos origin = mc.player.blockPosition();
        lastScanOrigin = origin.immutable();
        lastScanTick = tick;
        int rangeSquared = range * range;
        int minChunkX = Math.floorDiv(origin.getX() - range, 16);
        int maxChunkX = Math.floorDiv(origin.getX() + range, 16);
        int minChunkZ = Math.floorDiv(origin.getZ() - range, 16);
        int maxChunkZ = Math.floorDiv(origin.getZ() + range, 16);
        Set<BlockPos> next = new HashSet<>();

        java.util.function.Predicate<net.minecraft.world.level.block.state.BlockState> target =
                state -> {
                    Block block = state.getBlock();
                    return (STORAGE.enabled && STORAGE.matches(block))
                            || (SPAWNERS.enabled && block == Blocks.SPAWNER)
                            || (CUSTOM_BLOCKS.enabled && CUSTOM_BLOCKS.matches(block));
                };

        for (int cx = minChunkX; cx <= maxChunkX; cx++) {
            for (int cz = minChunkZ; cz <= maxChunkZ; cz++) {
                var chunk = mc.level.getChunkSource().getChunkNow(cx, cz);
                if (chunk == null) continue;
                chunk.findBlocks(target, (pos, state) -> {
                    if (pos.distSqr(origin) <= rangeSquared) next.add(pos.immutable());
                });
            }
        }

        FOUND.clear();
        FOUND.addAll(next);
    }

"""
source = source[:scan_start] + scan_block + source[scan_end:]

# Range is 8-200 in both the visual slider and its click/drag handler.
source = source.replace('slider(g,"Range",selected.range,8,32,', 'slider(g,"Range",selected.range,8,200,')
source = source.replace('clickSlider(mx,my,y+162,8,32,', 'clickSlider(mx,my,y+162,8,200,')

# Make the panel fit shorter screens and give the content area real wheel scrolling.
source = source.replace(
    "        private int panelX, panelY, panelW = 820, panelH = 560;",
    "        private int panelX, panelY, panelW = 820, panelH = 560;" + chr(10) + "        private int scrollOffset = 0;"
)
source = source.replace(
    "panelX = (width-panelW)/2; panelY=(height-panelH)/2;",
    "panelH = Math.min(560, Math.max(360, height - 40)); panelX = (width-panelW)/2; panelY=(height-panelH)/2;"
)
source = source.replace(
    "            if (tab == 2) drawAppearance(g,mx,my); else if (settings) drawSettings(g,mx,my); else drawModules(g,mx,my);",
    """            g.enableScissor(panelX+170,panelY+62,panelX+panelW-12,panelY+panelH-68);
            g.pose().pushMatrix();
            g.pose().translate(0.0F, -scrollOffset);
            if (tab == 2) drawAppearance(g,mx,my); else if (settings) drawSettings(g,mx,my); else drawModules(g,mx,my);
            g.pose().popMatrix();
            g.disableScissor();"""
)
source = source.replace(
    "            double mx = event.x(), my = event.y();",
    "            double mx = event.x(), my = event.y();" + chr(10) + "            double contentMy = my + scrollOffset;"
)
source = source.replace("handleAppearanceClick(mx, my); return true;", "handleAppearanceClick(mx, contentMy); return true;")
source = source.replace("clickCard(STORAGE,mx,my,panelY+130)", "clickCard(STORAGE,mx,contentMy,panelY+130)")
source = source.replace("clickCard(SPAWNERS,mx,my,panelY+215)", "clickCard(SPAWNERS,mx,contentMy,panelY+215)")
source = source.replace("clickCard(CUSTOM_BLOCKS,mx,my,panelY+300)", "clickCard(CUSTOM_BLOCKS,mx,contentMy,panelY+300)")
source = source.replace("else if(settings){ handleSettingClick(mx,my); }", "else if(settings){ handleSettingClick(mx,contentMy); }")
source = source.replace(
    "if (event.button() == 1 && settings) { handleSettingClick(event.x(), event.y()); return true; }",
    "if (event.button() == 1 && settings) { handleSettingClick(event.x(), event.y() + scrollOffset); return true; }"
)
scroll_method = """        @Override public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
            if (mouseX < panelX+170 || mouseX > panelX+panelW-12
                    || mouseY < panelY+62 || mouseY > panelY+panelH-68) {
                return super.mouseScrolled(mouseX, mouseY, scrollX, scrollY);
            }
            int contentHeight = settings ? 491 : (tab == 2 ? 406 : 402);
            int visibleHeight = panelH - 130;
            int maxScroll = Math.max(0, contentHeight - visibleHeight);
            scrollOffset = Math.max(0, Math.min(maxScroll,
                    scrollOffset - (int)Math.round(scrollY * 28.0)));
            return true;
        }

"""
if "        @Override public boolean mouseScrolled(double mouseX" not in source:
    source = source.replace("        @Override public boolean isPauseScreen()", scroll_method + "        @Override public boolean isPauseScreen()")

# Reset the scroll position when navigating to another page or module.
source = source.replace("tab=0;settings=false;return true;", "tab=0;settings=false;scrollOffset=0;return true;")
source = source.replace("tab=1;settings=false;return true;", "tab=1;settings=false;scrollOffset=0;return true;")
source = source.replace("tab=2;settings=false;return true;", "tab=2;settings=false;scrollOffset=0;return true;")
source = source.replace("selected=STORAGE;settings=true;return true;", "selected=STORAGE;settings=true;scrollOffset=0;return true;")
source = source.replace("selected=SPAWNERS;settings=true;return true;", "selected=SPAWNERS;settings=true;scrollOffset=0;return true;")
source = source.replace("selected=CUSTOM_BLOCKS;settings=true;return true;", "selected=CUSTOM_BLOCKS;settings=true;scrollOffset=0;return true;")
source = source.replace("selected=m;settings=true;", "selected=m;settings=true;scrollOffset=0;")

java_path.write_text(source)

build = build_path.read_text()
build = build.replace('implementation "net.fabricmc:fabric-loader:', 'modImplementation "net.fabricmc:fabric-loader:')
build = build.replace('implementation "net.fabricmc.fabric-api:fabric-api:', 'modImplementation "net.fabricmc.fabric-api:fabric-api:')

# Minecraft 26.1+ uses the non-remapping Loom plugin: the loader is a
# regular Java dependencies; this Loom plugin does not create modImplementation.
build = build.replace(
    'modImplementation "net.fabricmc:fabric-loader:',
    'implementation "net.fabricmc:fabric-loader:'
)

build = build.replace(
    'modImplementation "net.fabricmc.fabric-api:fabric-api:',
    'implementation "net.fabricmc.fabric-api:fabric-api:'
)

build_path.write_text(build)

if len(sys.argv) > 3:
    readme_path = Path(sys.argv[3])
    if readme_path.exists():
        readme = readme_path.read_text()
        readme = "\n".join(line for line in readme.splitlines() if "Player ESP" not in line)
        readme_path.write_text(readme + "\n")
