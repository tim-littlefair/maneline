package net.heretical_camelid.maneline.lib.registries;

class PresetCsvGenerator implements PresetRegistry.Visitor {
    String m_outputPath;
    StringBuilder m_stringBuilder;
    final int m_maxModules;
    static final String m_headerLineFormat = "%4s,%-20s,%s,%-9s\n";
    static final String m_dataLineFormat = "%4d,%-20s,%s,%-9s\n";

    PresetCsvGenerator(String outputPath) {
        m_outputPath = outputPath;
        m_stringBuilder = new StringBuilder();

        // TODO: 
        // Support variable number of modules using a ctor arg
        // for GT/GTX, populate from the provider based on the 
        // known capabilities of the amp model.
        // While we are limited to classic/LT/MMP 5 is always 
        // the limit, this is probably also true of LTX
        m_maxModules = 5;

        assert m_maxModules <= 9:
            "PresetCSVGenerator does not support signal chains with more than 9 modules"
        ;
    }

    @Override
    public void visitBeforeRecords(PresetRegistry registry) {
        StringBuilder moduleHeadings = new StringBuilder();
        for(int i=1; i<=m_maxModules; ++i) {
            moduleHeadings.append(String.format("module%d,",i));
        }
        m_stringBuilder.append(String.format(
            m_headerLineFormat,
            "slot","name", moduleHeadings.toString(),"fhau-hash"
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
            m_dataLineFormat,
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
