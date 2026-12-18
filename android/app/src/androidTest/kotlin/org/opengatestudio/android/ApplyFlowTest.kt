package org.opengatestudio.android

import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

@RunWith(AndroidJUnit4::class)
class ApplyFlowTest {
    @get:Rule val ui = createAndroidComposeRule<MainActivity>()

    @Test fun liveApplyWithoutCameraRemainsOpen() {
        ui.waitUntil(60000) {
            ui.onAllNodesWithText("Checking…").fetchSemanticsNodes().isEmpty()
        }
        ui.onNodeWithText("FW 2.02", substring = true).performClick()
        ui.onNodeWithText("Apply Safe Daily 3:2 (~6s)").assertIsEnabled().performClick()
        ui.waitUntil(15000) {
            ui.onAllNodesWithText("No Sony camera connected", substring = true).fetchSemanticsNodes().isNotEmpty()
        }
        ui.onNodeWithText("Apply Safe Daily 3:2 (~6s)").assertIsEnabled()
    }

    @Test fun applyFlowWithoutUsbAndWithSimulatedPixelCorrection() {
        ui.waitUntil(60000) {
            ui.onAllNodesWithText("Checking…").fetchSemanticsNodes().isEmpty()
        }
        ui.onNodeWithTag("camera_selector").performClick()
        ui.onNodeWithText("a7S III 5.01").performClick()
        ui.onNodeWithTag("firmware_consent").performClick()
        ui.onNodeWithTag("express_apply").assertIsEnabled().performClick()
        ui.waitUntil(15000) {
            ui.onAllNodesWithText("No Sony camera connected", substring = true).fetchSemanticsNodes().isNotEmpty()
        }
        // A second attempt must also remain in the Activity, with no engine session created.
        ui.onNodeWithTag("express_apply").assertIsEnabled().performClick()
        ui.waitForIdle()
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val liveSessions = File(context.filesDir, "sessions").walkTopDown().filter { it.isFile && it.extension == "json" }.toList()
        check(liveSessions.none { it.readText().contains("\"mode\": \"live_usb\"") })
        ui.onNodeWithText("Simulation").performScrollTo().performClick()
        ui.waitForIdle()
        ui.onNodeWithContentDescription("Advanced and diagnostics").performClick()
        ui.onNodeWithTag("pixel_checkbox").performScrollTo().performClick().assertIsOn()
        ui.onNodeWithTag("express_apply").assertIsEnabled().performClick()
        ui.waitUntil(30000) {
            ui.onAllNodesWithText("VERDICT READY (open gate applied)", substring = true).fetchSemanticsNodes().isNotEmpty()
        }
        val allJson = context.filesDir.walkTopDown().filter { it.isFile && it.extension == "json" }.map { it.readText() }.toList()
        check(allJson.any { it.contains("U16") && it.contains("W16") && it.contains("ddxbase") }) { "Combined pixel steps absent from simulated session" }
        ui.waitUntil(15000) { runCatching { ui.onNodeWithText("Restore Stock").assertIsEnabled() }.isSuccess }
        ui.onNodeWithText("Restore Stock").performScrollTo().performClick()
        ui.waitUntil(30000) {
            context.filesDir.walkTopDown().filter { it.isFile && it.extension == "json" }.any {
                val json = it.readText()
                json.contains("W17") && json.contains("U17") && json.contains("ddxbase")
            }
        }
        ui.onNodeWithTag("camera_selector").assertExists()
    }
    @Test fun fx2CombinedPixelApplyRestoreSimulation() {
        ui.waitUntil(60000) { ui.onAllNodesWithText("Checking…").fetchSemanticsNodes().isEmpty() }
        ui.onNodeWithTag("camera_selector").performClick()
        ui.onNodeWithText("FX2 (experimental) 1.01").performClick()
        ui.onNodeWithTag("firmware_consent").performClick()
        ui.onNodeWithText("Cinema Full 3:2").assertDoesNotExist()
        ui.onNodeWithText("Simulation").performScrollTo().performClick()
        ui.onNodeWithContentDescription("Advanced and diagnostics").performClick()
        ui.onNodeWithTag("pixel_checkbox").performScrollTo().performClick().assertIsOn()
        ui.onNodeWithTag("express_apply").assertIsEnabled().performClick()
        ui.waitUntil(30000) {
            ui.onAllNodesWithText("VERDICT READY (FX2 applied)", substring = true).fetchSemanticsNodes().isNotEmpty()
        }
        ui.waitUntil(15000) { runCatching { ui.onNodeWithText("Restore Stock").assertIsEnabled() }.isSuccess }
        ui.onNodeWithText("Restore Stock").performScrollTo().performClick()
        ui.waitUntil(30000) {
            ui.onAllNodesWithText("VERDICT READY (FX2 stock)", substring = true).fetchSemanticsNodes().isNotEmpty()
        }
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val records = File(context.filesDir, "sessions/fx2-summary").listFiles()!!.map { it.readText() }
        check(records.any { it.contains("d16") && it.contains("e16") && it.contains("ddxbase") })
        check(records.any { it.contains("e17") && it.contains("d17") })
    }

}
