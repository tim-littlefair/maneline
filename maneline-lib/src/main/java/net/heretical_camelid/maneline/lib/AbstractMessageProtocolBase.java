package net.heretical_camelid.maneline.lib;



import java.io.FileNotFoundException;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.Charset;
import java.util.HashMap;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import org.json.JSONObject;
import org.json.JSONArray;

import net.heretical_camelid.maneline.lib.interfaces.IDeviceTransport;
import net.heretical_camelid.maneline.lib.interfaces.ILoggingAgent;
import net.heretical_camelid.maneline.lib.interfaces.IPresetResponseReader;
import net.heretical_camelid.maneline.lib.presets.DspModule;
import net.heretical_camelid.maneline.lib.registries.PresetRecord;
import net.heretical_camelid.maneline.lib.registries.PresetRegistry;

enum ModalContext_e {
    MC_INITIAL,
    MC_CONNECTING,
    MC_GETTING_PRESET_NAMES,
    MC_GETTING_PRESET_DEFINITIONS,
    MC_RUNNING,
    MC_FAILED,
    MD_EXITED,
};

/**
 * This class provides some shared utility functions required
 * for message protocol implementation classes, and defines
 * abstract functions for the high-level operations an
 * implementation is expected to provide.
 */
public abstract class AbstractMessageProtocolBase {
    static IPresetResponseReader s_presetResponseReader = null;
    static String s_outputPath = null;
    private static ILoggingAgent s_loggingAgent = null;
    int m_currentPresetIndex;
    String m_currentPresetDetails;
    String m_firmwareVersion;
    ModalContext_e m_modalContext;


    public static void setLoggingAgent(ILoggingAgent loggingAgent) {
        s_loggingAgent = loggingAgent;
    }

    public static void setOutputPath(String outputPath) {
        s_outputPath = outputPath;
    }

    // Abstract interface begins
    public abstract int doStartup(String[] firmwareVersionEtc);
    public abstract int getPresetNamesList(PresetRegistry presetRegistry);

    public abstract void startHeartbeatThread();
    public abstract int switchPreset(int slotIndex);

    public abstract void doShutdown();

    public abstract String getStatus();

    public String getFirmwareVersion() {
        return m_firmwareVersion;
    }

    // future
    // public abstract String getPresetDefinition(int slotIndex);
    // public abstract int switchToPreset(int slotIndex);
    // Abstract interface ends

    // Status constants
    public static final int STATUS_OK = 0;
    public static final int STATUS_WRITE_FAIL = -101;
    public static final int STATUS_READ_FAIL = -102;
    public static final int STATUS_REASSEMBLY_FAIL = -103;
    public static final int STATUS_PARSE_FAIL = -104;
    public static final int STATUS_PRESET_FAIL = -105;
    public static final int STATUS_OTHER_FAIL = -109;
    public static final int STATUS_PRESET_WRAP_WARN = 201;

    protected IDeviceTransport m_deviceTransport;

    protected AbstractMessageProtocolBase() {
        m_deviceTransport = null;
        m_currentPresetIndex = -1;
        m_currentPresetDetails = null;
        m_modalContext = ModalContext_e.MC_INITIAL;
        m_firmwareVersion = null;
    }

    public void setDeviceTransport(IDeviceTransport deviceTransport) {
        m_deviceTransport = deviceTransport;
    }
    protected static void log(String message) {
        if(s_loggingAgent!=null) {
            s_loggingAgent.appendToLog(message);
            /*
            System.out.println(String.format(
                "Logged to txn %s: %s",
                s_loggingAgent.getTransactionName(), message
            ));
            // */
        } else {
            System.out.println(message);
        }
    }

    protected static void log(String message, HashMap<String, String> extraAttributes) {
        if(s_loggingAgent!=null) {
            s_loggingAgent.appendToLog(message,extraAttributes);
        } else {
            System.out.println(message);
        }
    }

    public static void colonSeparatedHexToByteArray(String colonSeparatedHex, byte[] byteArray) {
        String byteHexArray[] = colonSeparatedHex.split(":");
        assert byteArray.length >= byteHexArray.length;
        for (int i = 0; i < byteHexArray.length; ++i) {
            byteArray[i] = (byte) Integer.parseInt(byteHexArray[i], 16);
        }
    }

    // This function is based on upstream hid4java's BaseExample.printAsHex()
    // The original prints a buffer in full regardless of whether
    // it is mostly zero-filled.
    // This variant replaces trailing zero bytes with '00 ...'
    // (if and only if at least two trailing zero bytes are present).
    // This allows larger buffers to be used without blowing out
    // log files with empty bytes (e.g. for the report descriptor).
    // This variant is also suitable for use with both sent
    // and received data, and is controlled by an enablement variable
    public static boolean enable_printAsHex2=true;
    public static void logAsHex2(byte[] dataSentOrReceived, String directionChar) {
        if(s_loggingAgent==null) {
            return;
        }
        s_loggingAgent.appendToLog(bufferToHex2(dataSentOrReceived, directionChar));
    }

    public static String bufferToHex2(byte[] dataSentOrReceived, String prefixString) {
        StringBuffer sb = new StringBuffer();
        sb.append(String.format("%s [%02d]:", prefixString, dataSentOrReceived.length));
        int trailingZeroByteCount = -1; // -1 signifies 'no non-zero bytes seen yet'
        for (int i = dataSentOrReceived.length-1; i>0; --i) {
            if (dataSentOrReceived[i]!=0) {
                trailingZeroByteCount = dataSentOrReceived.length - i - 1;
                break;
            }
        }
        for (int i = 0; i< dataSentOrReceived.length; ++i) {
            sb.append(String.format(" %02x", dataSentOrReceived[i]));
            if (dataSentOrReceived.length-i==trailingZeroByteCount) {
                sb.append(" ...");
                break;
            }
        }
        return sb.toString();
    }

    public static String getStringAttribute(
        String jsonDefinitionText, String attributeName
    ) {
        Pattern attrDefinitionPattern = Pattern.compile(
            String.format("\"%s\":[ ]*\"([^\"]*)\"", attributeName)
        );
        Matcher m = attrDefinitionPattern.matcher(jsonDefinitionText);

        if (m.find()) {
            assert m.groupCount() == 1;
            return m.group(1);
        } else {
            return null;
        }
    }

    public static String displayName(String jsonDefinitionText) {
        String name = getStringAttribute(jsonDefinitionText,"displayName");
        if(name==null) {
            name = "_name_not_found_";
        }
        return name;
    }
    void appendToLog(String message, Map<String,String> extraAttributes) {
        if(s_loggingAgent!=null) {
            s_loggingAgent.appendToLog(message,extraAttributes);
        }
    }
    void setLogTransactionName(String transactionName) {
        assert s_loggingAgent != null;
        s_loggingAgent.setTransactionName(transactionName);
    }

    public void logAmpDetails(JSONObject ampDetails) {
        assert AbstractMessageProtocolBase.s_outputPath != null;
        try {
            FileOutputStream ampDetailsStream = new FileOutputStream(s_outputPath + "/amp-details.json");
            ampDetailsStream.write(ampDetails.toString().getBytes());
            ampDetailsStream.close();        
        }
        catch(IOException e) {
            throw new RuntimeException(e);
        }
    }

    protected void logCurrentPresetDetails() {
        assert AbstractMessageProtocolBase.s_outputPath != null;
        PresetRecord currentPresetRecord = PresetRegistry.getPresetRecord(m_currentPresetIndex);
        if(currentPresetRecord!=null) {
            JSONObject presetDetails = new JSONObject();
            presetDetails.put(
                "psslot",
                String.format("%02d",m_currentPresetIndex)
            );
            presetDetails.put(
                "psname_full",
                currentPresetRecord.displayName()
            );
            JSONArray dspUnitArray = new JSONArray();
            for(int i=0; i<currentPresetRecord.m_preset.signalChain().size(); ++i) {
                DspModule m = currentPresetRecord.m_preset.signalChain().get(i);
                if(m!=null) {
                    presetDetails.put(
                        String.format("psline%d",i+1),
                        m.m_genericName
                    );
                    JSONObject dspUnitDetails = new JSONObject();
                    dspUnitDetails.put("type",m.m_nodeId);
                    dspUnitDetails.put("name", m.m_genericName);
                    for(String paramKey: m.m_parameters.keySet()) {
                        dspUnitDetails.put(paramKey,m.m_parameters.get(paramKey));
                    }
                    dspUnitArray.put(dspUnitDetails);
                }
            }
            presetDetails.put("dspUnits",dspUnitArray);

            try {
                FileOutputStream presetDetailsStream = new FileOutputStream(
                    AbstractMessageProtocolBase.s_outputPath + "/preset-details.json"
                );
                log(presetDetails.toString(4));
                presetDetailsStream.write(presetDetails.toString(4).getBytes(Charset.defaultCharset()));
                presetDetailsStream.close();
                s_loggingAgent.appendToLog("LCPD8 " + presetDetails.get("psname_full"));
            } catch (FileNotFoundException e) {
                throw new RuntimeException(e);
            } catch (IOException e) {
                throw new RuntimeException(e);
            }

            String displayName = currentPresetRecord.displayName().strip().replaceAll("\\s+"," ");
            String effectDetails = currentPresetRecord.effects(
                PresetRecord.EffectsLevelOfDetails.MODULES_AND_PARAMETERS
            );
            m_currentPresetDetails = String.format(
                "Preset info: name=%s (slot=%02d)\nSignal Chain:\n%s",
                displayName,m_currentPresetIndex,effectDetails
            );
            log(m_currentPresetDetails);
            try {
                FileOutputStream productInfoStream = new FileOutputStream(
                    AbstractMessageProtocolBase.s_outputPath + "/current-preset-details.txt"
                );
                productInfoStream.write(m_currentPresetDetails.getBytes(Charset.defaultCharset()));
                productInfoStream.close();
            } catch (FileNotFoundException e) {
                throw new RuntimeException(e);
            } catch (IOException e) {
                throw new RuntimeException(e);
            }
        } else {
            m_currentPresetDetails = "No preset record found for index " + m_currentPresetIndex;
        }
    }
}
