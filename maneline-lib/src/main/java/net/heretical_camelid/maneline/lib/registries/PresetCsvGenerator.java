package net.heretical_camelid.maneline.lib.registries;

class PresetCsvGenerator implements PresetRegistry.Visitor {
    private static final String DATA_LINE_FORMAT = "%4d,%-20s,%-18s,%-18s,%-18s,%-18s,%-18s,%-9s\n";
    private static final String HEADER_LINE_FORMAT = DATA_LINE_FORMAT.replace("%4d","%4s");
    String m_outputPath;
    StringBuilder m_stringBuilder;


    PresetCsvGenerator(String outputPath) {
        m_outputPath = outputPath;
        m_stringBuilder = new StringBuilder();
    }

    @Override
    public void visitBeforeRecords(PresetRegistry registry) {
        m_stringBuilder.append(String.format(
            HEADER_LINE_FORMAT,
            "slot","name", "stomp","mod","amp","delay","reverb","fhau-hash"
        ));
    }
    @Override
    public void visitRecord(int slotIndex, Object record) {
        PresetRecord prb = (PresetRecord) record;
        assert prb != null;
        String moduleTypes[] = new String[5];
        // Fill the moduleTypes array from the back to the front
        int nextSlotToFill=4;
        for(int i=4;i>=0;--i) {
            String modTypeAndName = prb.moduleTypeAndName(i);
            if(modTypeAndName == null) {
                // continue;
                moduleTypes[nextSlotToFill] = "-passthru-";
                nextSlotToFill--;
            } else {
                moduleTypes[nextSlotToFill] = modTypeAndName.split(":")[0];
                nextSlotToFill--;
            }
        }

        m_stringBuilder.append(String.format(
            DATA_LINE_FORMAT,
            slotIndex,
            prb.displayName(),
            moduleTypes[0], moduleTypes[1], moduleTypes[2],moduleTypes[3],moduleTypes[4],
            prb.audioHash()
        ));
    }

    @Override
    public void visitAfterRecords(PresetRegistry registry) {
        PresetRegistry.outputToFile(
            m_outputPath, m_stringBuilder.toString().getBytes()
        );
    }
}
