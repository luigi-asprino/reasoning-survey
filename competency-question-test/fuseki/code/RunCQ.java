import java.nio.file.*; import java.util.*; import java.util.concurrent.*; import java.io.*;
import org.apache.jena.rdf.model.*; import org.apache.jena.riot.*; import org.apache.jena.query.*;
import org.apache.jena.reasoner.*; import org.apache.jena.reasoner.rulesys.*;
import org.apache.jena.shacl.*; import org.apache.jena.atlas.json.*;

public class RunCQ {
  static String term(org.apache.jena.rdf.model.RDFNode n){ return n==null?"":n.isAnon()?"_:b":n.toString(); }
  public static void main(String[] a) throws Exception {
    String reasoner=a[0]; String manifest=a[1]; String queries=a[2]; String out=a[3];
    String rules=a[4].equals("-")?null:a[4]; String extra=a[5].equals("-")?null:a[5];
    long limit=Long.parseLong(a[6]);
    Model base=ModelFactory.createDefaultModel();
    for(String f: Files.readAllLines(Path.of(manifest))) RDFDataMgr.read(base,f, f.endsWith(".owl")?Lang.RDFXML:Lang.TURTLE);
    if(extra!=null) RDFDataMgr.read(base,extra);
    Set<String> done=new HashSet<>();
    if(Files.exists(Path.of(out))) for(String l:Files.readAllLines(Path.of(out))) if(l.startsWith("{")) done.add(JSON.parse(l).get("id").getAsString().value());
    PrintWriter w=new PrintWriter(new FileWriter(out,true),true);
    Reasoner r=switch(reasoner){ case "none"->null; case "transitive"->ReasonerRegistry.getTransitiveReasoner();
      case "rdfs"->ReasonerRegistry.getRDFSReasoner(); case "owl-micro"->ReasonerRegistry.getOWLMicroReasoner();
      case "owl-mini"->ReasonerRegistry.getOWLMiniReasoner(); case "owl"->ReasonerRegistry.getOWLReasoner();
      default->{ GenericRuleReasoner g=new GenericRuleReasoner(Rule.rulesFromURL(rules)); g.setMode(GenericRuleReasoner.FORWARD_RETE); yield g; } };
    ExecutorService ex=Executors.newSingleThreadExecutor(t->{Thread th=new Thread(null,t,"q",512L<<20); th.setDaemon(true); return th;});
    final Model m; long t0=System.currentTimeMillis();
    if(r==null) m=base; else { InfModel inf=ModelFactory.createInfModel(r,base);
      Future<?> f=ex.submit(()->inf.prepare());
      try{ f.get(limit,TimeUnit.SECONDS);}catch(TimeoutException e){ System.out.println("PREPARE_TIMEOUT"); System.exit(3);} m=inf; }
    System.out.println("prepared "+(System.currentTimeMillis()-t0)+" ms, explicit "+base.size()); 
    JsonArray qs=JSON.parse(Files.readString(Path.of(queries))).get("q").getAsArray();
    for(JsonValue v:qs){ JsonObject q=v.getAsObject(); String id=q.get("id").getAsString().value(); if(done.contains(id)) continue;
      String kind=q.get("kind").getAsString().value(); String body=q.get("query").getAsString().value();
      JsonObject o=new JsonObject(); o.put("id",id); long s=System.currentTimeMillis();
      Future<?> f=ex.submit(()->{ try{
        if(kind.equals("shacl")){ Model sm=ModelFactory.createDefaultModel(); RDFDataMgr.read(sm,new StringReader(body),null,Lang.TURTLE);
          ValidationReport rep=ShaclValidator.get().validate(Shapes.parse(sm.getGraph()),m.getGraph());
          JsonArray rows=new JsonArray(); rep.getEntries().forEach(e->rows.add(e.focusNode().toString())); o.put("rows",rows); o.put("n",rows.size()); }
        else { Query query=QueryFactory.create(body);
          try(QueryExecution qe=QueryExecutionFactory.create(query,m)){
            if(query.isAskType()){ o.put("ask",qe.execAsk()); }
            else { ResultSet rs=qe.execSelect(); TreeSet<String> rows=new TreeSet<>();
              while(rs.hasNext()){ QuerySolution sol=rs.next(); StringBuilder sb=new StringBuilder(); for(String var:rs.getResultVars()) sb.append(term(sol.get(var))).append('\t'); rows.add(sb.toString()); }
              JsonArray ar=new JsonArray(); rows.forEach(ar::add); o.put("rows",ar); o.put("n",rows.size()); } } }
        } catch(Throwable e){ o.put("error",e.getClass().getSimpleName()+": "+String.valueOf(e.getMessage()).split("\n")[0]); } });
      try{ f.get(limit,TimeUnit.SECONDS); }
      catch(TimeoutException e){ JsonObject t=new JsonObject(); t.put("id",id); t.put("error","timeout"); w.println(JSON.toStringFlat(t)); System.exit(2); }
      o.put("ms",System.currentTimeMillis()-s); w.println(JSON.toStringFlat(o)); }
    System.exit(0);
  }
}
