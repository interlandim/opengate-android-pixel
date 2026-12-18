package org.opengatestudio.android

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.chaquo.python.Python
import org.json.JSONArray
import org.junit.Test
import org.junit.runner.RunWith

/** Actual Kotlin/Java -> Chaquopy conversion, not Python-only dictionary mocks. */
class JavaDescriptorFixture {
    var model = "ILCE-7SM3"
    var service = false
    var transfers = 0
    fun findDevices(vendor: Int?): List<Map<String, Any>> = listOf(mapOf(
        "deviceId" to 7, "idVendor" to 0x054c,
        "idProduct" to (if (service) 0x0336 else 0x0d16),
        "productName" to model, "hasPermission" to true,
        "interfaces" to listOf(mapOf("number" to 0,
            "interfaceClass" to (if (service) 255 else 8),
            "interfaceSubclass" to 6, "interfaceProtocol" to 80,
            "endpoints" to listOf(mapOf("address" to 129, "attributes" to 2, "maxPacketSize" to 512),
                                  mapOf("address" to 2, "attributes" to 2, "maxPacketSize" to 512))))))
    fun findDevicesJson(vendor: Int?): String = JSONArray(findDevices(vendor)).toString()
    fun bulkWrite(handle: Int, ep: Int, data: ByteArray, timeout: Int): Int {
        transfers++; error("Enumeration test must never send camera data")
    }
}

@RunWith(AndroidJUnit4::class)
class UsbPythonBridgeTest {
    @Test fun kotlinDescriptorsReachPythonAndPmcaAcrossReconnect() {
        val ins = InstrumentationRegistry.getInstrumentation()
        val bridge = ChaquopyRuntimeBridge(ins.targetContext)
        check(bridge.bootstrapKitFromAssets().ok)
        val py = Python.getInstance()
        val fixture = JavaDescriptorFixture()
        val globals = py.getModule("builtins").callAttr("dict")
        globals.callAttr("__setitem__", "fixture", fixture)
        globals.callAttr("__setitem__", "root", bridge.unpackDir.absolutePath)
        globals.callAttr("__setitem__", "legacy_source", ins.context.assets.open("legacy_usb_bridge_shim.py").bufferedReader().use { it.readText() })
        py.getModule("builtins").callAttr("exec", """
import sys, types
legacy = types.ModuleType('legacy_usb_shim_test')
sys.modules[legacy.__name__] = legacy
exec(legacy_source, legacy.__dict__)
old_recognized = False
try:
    old_recognized = len(legacy.AndroidUsbBackend(fixture).find(find_all=True, idVendor=0x054c)) == 1
except Exception:
    pass
assert not old_recognized, 'Legacy bridge unexpectedly recognized the Java descriptor: investigate test assumptions'
sys.path.insert(0, root + '/transport/third_party/sony-pmca-re')
from opengate_android.usb_bridge_shim import install_usb_shim, uninstall_usb_shim, describe_bridge_devices
for service in (False, True, False):
    fixture.setService(service)
    wanted = 255 if service else 8
    descriptors = describe_bridge_devices(fixture)
    assert len(descriptors) == 1 and descriptors[0]['interfaces'][0]['interfaceClass'] == wanted
    install_usb_shim(fixture)
    from pmca.usb.driver.generic import libusb
    found = list(libusb._listDevices(0x054c, wanted))
    assert len(found) == 1, (service, descriptors)
    assert not list(libusb._listDevices(0x054c, 8 if service else 255))
    uninstall_usb_shim()
from opengate_android.fx2_adapter import kit
with kit(root, root + '/fx2-test-sessions'):
    fixture.setModel('ILME-FX2')
    for service in (False, True, False):
        fixture.setService(service)
        install_usb_shim(fixture)
        from pmca.usb.driver.generic import libusb
        assert len(list(libusb._listDevices(0x054c, 255 if service else 8))) == 1
        uninstall_usb_shim()
assert fixture.getTransfers() == 0
""".trimIndent(), globals)
    }
}
