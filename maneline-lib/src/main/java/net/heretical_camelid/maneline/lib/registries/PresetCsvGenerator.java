package net.heretical_camelid.maneline.lib.registries;

import java.util.ArrayList;

class PresetCsvGenerator implements PresetRegistry.Visitor {
    String m_outputPath;
    StringBuilder m_stringBuilder;
    final int m_maxModules;
    static final String m_headerLineFormat = "%4s,%-20s,%s%-9s\n";
    static final String m_dataLineFormat = "%4d,%-20s,%s%-9s\n";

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
        m_stringBuilder.append(String.format(
            m_dataLineFormat,
            slotIndex,
            prb.displayName(),
            renderModuleInfo(prb),
            prb.audioHash()
        ));
    }

    @Override
    public void visitAfterRecords(PresetRegistry registry) {
        PresetRegistry.outputToFile(
            m_outputPath, m_stringBuilder.toString().getBytes()
        );
    }

    private String renderModuleInfo(PresetRecord pr) {
        ArrayList<String> moduleStrings = new ArrayList<>(m_maxModules);
        int ampPos = -1;
        int ampTargetPos = m_maxModules/2;
        int fxBeforeAmp = 0;
        int fxAfterAmp = 0;
        for(int i=0; i<m_maxModules; ++i) {
            String modTypeAndName = pr.moduleTypeAndName(i);
            if(modTypeAndName == null) {   
                continue;
            } else if(modTypeAndName.contains("Passthru")) {
                continue;
            }
            moduleStrings.add(modTypeAndName);
            if(modTypeAndName.startsWith("amp:")) {
                ampPos = fxBeforeAmp;
            } else if(ampPos==-1) {
                fxBeforeAmp += 1;
            } else {
                fxAfterAmp += 1;
            }
        }

        while(true) {
            // System.out.println(String.format("> bef:%d aft:%d pos:%d",fxBeforeAmp, fxAfterAmp,ampPos));
            if(fxBeforeAmp+fxAfterAmp+1==m_maxModules) {
                break;
            } else if(ampPos<ampTargetPos && ampPos<fxBeforeAmp+1) {
                moduleStrings.add(ampPos,"--passthru--");
                fxBeforeAmp+=1;
                ampPos+=1;
            } else if(ampPos>=ampTargetPos && moduleStrings.size()<m_maxModules) {
                moduleStrings.add(ampPos+1,"--passthru--");
                fxAfterAmp+=1;
            } else {
                // We don't expect to come here
                // System.out.println(String.format("! bef:%d aft:%d pos:%d",fxBeforeAmp, fxAfterAmp,ampPos));
                break;
            }
            // System.out.println(String.format("< bef:%d aft:%d pos:%d",fxBeforeAmp, fxAfterAmp,ampPos));
        }

        StringBuilder sb = new StringBuilder();
        for(int i=0; i<m_maxModules; ++i) {
            sb.append(String.format("%s,",moduleStrings.get(i)));
        }
        return sb.toString();
    }

    static public void main(String[] argv) {
        // Unit tests
        System.out.println("Hello World");
        System.exit(0);
    }
}
