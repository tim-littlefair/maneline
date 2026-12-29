package net.heretical_camelid.maneline.desktop_app;

import net.heretical_camelid.maneline.lib.interfaces.IDeviceTransport;
import org.hid4java.HidDevice;


class DeviceTransportHid4Java implements IDeviceTransport {
    private final int READ_TIMEOUT_MS = 200;

    final HidDevice m_hidDevice;

    DeviceTransportHid4Java(HidDevice hidDevice) {
        m_hidDevice = hidDevice;
    }

    @Override
    public int read(byte[] packetBuffer) {
        return m_hidDevice.read(packetBuffer, READ_TIMEOUT_MS);
    }

    @Override
    public int write(byte[] commandBytes) {
        return m_hidDevice.write(commandBytes, commandBytes.length,(byte) 0,true);
    }

    @Override
    public String startupPresetRetrievalTimeString() {
        int usbProductId = m_hidDevice.getProductId();
        switch(usbProductId) {
            // LT series - only LT40S and LT50S tested to date
            // but I am reasonably confident that the LT25 variants
            // will have comparable performance
            case 0x0036: // Mustang LT50
            case 0x0037: // Mustang LT25
            case 0x0038: // Rumble LT25
            case 0x0046: // Mustang LT40S
                return "about 5 seconds";

            // 'Classic' series
            // Only Mustang I v2 has been tested
            // CPU performance of v1 generation not known
            // III/IV/V have a larger number of presets 
            // => we won't assume anything about any model
            // other than the one we have tested
            case 0x0014: // Mustang I v2 or Mustang II v2
                return "about 20 seconds";

            // A pessimistic default for anything we haven't 
            // tested yet
            default:
                return "anything up to 60 seconds";
        }
    }

    @Override
    public String getLastErrorMessage() {
        try {
            assert m_hidDevice!=null: "m_hidDevice==null";
            String lastErrorMessage = m_hidDevice.getLastErrorMessage();
            assert lastErrorMessage !=null: "m_hidDevice.getLastErrorMessage()==null";
            return lastErrorMessage;
        }
        catch(Exception e) {
            e.printStackTrace();
            System.out.print(e);
            return "Last error message not available";
        }
    }
}
