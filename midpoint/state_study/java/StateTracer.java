import com.sun.jdi.*;
import com.sun.jdi.connect.*;
import com.sun.jdi.event.*;
import com.sun.jdi.request.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/**
 * Method-level state tracer for the Java reference library, built on JDI.
 *
 * It launches lab.Harness in reference mode under a debugger, feeds it the case
 * array on stdin, and records every call into org.apache.commons.* made while a
 * lab.*Scenario.run(...) frame (one test case) is active. For each call it keeps
 * the arguments, receiver fields on entry and exit, the return value or the
 * exception that ended it, and its nested calls.
 *
 * Usage: StateTracer <classpath> <cases.json> <out.json>
 */
public final class StateTracer {
    static final int MAX_CALLS_PER_CASE = 6000;
    static final int DEPTH = 3;
    static final int MAX_ELEMS = 40;
    static final int MAX_STR = 400;

    static final class Node {
        String cls, method;
        int frameDepth;
        String args = "[]", thisIn = "null", thisOut = "null", ret = null, exc = null;
        String pendingExc = null;
        final List<Node> kids = new ArrayList<>();
        boolean attached = true;
    }

    static final class CaseTrace {
        final List<Node> calls = new ArrayList<>();
        int count = 0;
        boolean truncated = false;
    }

    public static void main(String[] argv) throws Exception {
        String classpath = argv[0];
        byte[] cases = Files.readAllBytes(Path.of(argv[1]));
        LaunchingConnector connector = Bootstrap.virtualMachineManager().defaultConnector();
        Map<String, Connector.Argument> args = connector.defaultArguments();
        args.get("main").setValue("lab.Harness reference");
        args.get("options").setValue("-Xmx768m -cp " + classpath);
        VirtualMachine vm = connector.launch(args);
        Process process = vm.process();
        ByteArrayOutputStream stdout = new ByteArrayOutputStream();
        Thread out = drain(process.getInputStream(), stdout);
        Thread err = drain(process.getErrorStream(), new ByteArrayOutputStream());
        // Feed stdin from another thread: the debuggee starts suspended, so a large
        // write would fill the pipe before the event loop below resumes it.
        Thread feeder = new Thread(() -> {
            try (OutputStream in = process.getOutputStream()) { in.write(cases); } catch (IOException ignored) { }
        });
        feeder.start();

        EventRequestManager erm = vm.eventRequestManager();
        for (String filter : new String[]{"org.apache.commons.*", "lab.*"}) {
            MethodEntryRequest entry = erm.createMethodEntryRequest();
            entry.addClassFilter(filter);
            entry.setSuspendPolicy(EventRequest.SUSPEND_EVENT_THREAD);
            entry.enable();
            MethodExitRequest exit = erm.createMethodExitRequest();
            exit.addClassFilter(filter);
            exit.setSuspendPolicy(EventRequest.SUSPEND_EVENT_THREAD);
            exit.enable();
        }
        ExceptionRequest exReq = erm.createExceptionRequest(null, true, true);
        exReq.setSuspendPolicy(EventRequest.SUSPEND_EVENT_THREAD);

        List<CaseTrace> traces = new ArrayList<>();
        CaseTrace current = null;
        Deque<Node> stack = new ArrayDeque<>();
        int rootDepth = -1;
        boolean done = false;
        EventQueue queue = vm.eventQueue();
        while (!done) {
            EventSet set = queue.remove();
            for (Event event : set) {
                if (event instanceof VMDeathEvent || event instanceof VMDisconnectEvent) { done = true; continue; }
                if (event instanceof MethodEntryEvent e) {
                    Method m = e.method();
                    String cls = m.declaringType().name();
                    if (cls.startsWith("lab.")) {
                        if (cls.endsWith("Scenario") && m.name().equals("run") && current == null) {
                            current = new CaseTrace();
                            rootDepth = e.thread().frameCount();
                            exReq.enable();
                        }
                        continue;
                    }
                    if (current == null || skip(m)) continue;
                    Node n = new Node();
                    if (m.isStaticInitializer()) {
                        n.cls = simple(cls); n.method = m.name(); n.frameDepth = e.thread().frameCount();
                        n.attached = false;
                        stack.push(n);
                        continue;
                    }
                    n.cls = simple(cls);
                    n.method = m.name();
                    StackFrame f = e.thread().frame(0);
                    n.frameDepth = e.thread().frameCount();
                    Node above = stack.peek();
                    if (above != null && !above.attached) {
                        n.attached = false;  // inside a static initializer or truncated subtree: no snapshots
                    } else if (current.count >= MAX_CALLS_PER_CASE) {
                        current.truncated = true;
                        n.attached = false;
                    } else {
                        current.count++;
                        n.args = snapList(f.getArgumentValues());
                        ObjectReference self = f.thisObject();
                        n.thisIn = (self == null || m.isConstructor()) ? "null" : snap(self, DEPTH, new HashSet<>());
                        Node parent = stack.peek();
                        if (parent == null) current.calls.add(n);
                        else if (parent.attached) parent.kids.add(n);
                        else n.attached = false;
                    }
                    stack.push(n);
                } else if (event instanceof MethodExitEvent e) {
                    Method m = e.method();
                    String cls = m.declaringType().name();
                    if (cls.startsWith("lab.")) {
                        if (current != null && cls.endsWith("Scenario") && m.name().equals("run")
                                && e.thread().frameCount() == rootDepth) {
                            traces.add(current);
                            current = null;
                            stack.clear();
                            exReq.disable();
                        }
                        continue;
                    }
                    if (current == null || skip(m) || stack.isEmpty()) continue;
                    Node top = stack.peek();
                    if (!top.method.equals(m.name()) || top.frameDepth != e.thread().frameCount()) continue;
                    Node n = stack.pop();
                    if (n.attached) {
                        if (n.pendingExc != null) n.exc = n.pendingExc;
                        else {
                            Value r = e.returnValue();
                            n.ret = (r instanceof VoidValue) ? "{\"t\":\"void\"}" : snap(r, DEPTH, new HashSet<>());
                        }
                        ObjectReference self = e.thread().frame(0).thisObject();
                        n.thisOut = self == null ? "null" : snap(self, DEPTH, new HashSet<>());
                    }
                } else if (event instanceof ExceptionEvent e) {
                    if (current == null || stack.isEmpty()) continue;
                    Location catchLoc = e.catchLocation();
                    List<StackFrame> frames = e.thread().frames();
                    int total = frames.size();
                    int catchDepth = 0;  // uncaught: every traced frame exits
                    if (catchLoc != null) {
                        for (int i = 0; i < total; i++) {
                            if (frames.get(i).location().method().equals(catchLoc.method())) {
                                catchDepth = total - i;
                                break;
                            }
                        }
                    }
                    // JDI reports no MethodExit for frames unwound by an exception, so
                    // close every traced frame above the handler's frame here.
                    String type = simple(e.exception().referenceType().name());
                    while (!stack.isEmpty() && stack.peek().frameDepth > catchDepth) {
                        Node n = stack.pop();
                        if (!n.attached) continue;
                        n.exc = type;
                        int index = total - n.frameDepth;
                        ObjectReference self = (index >= 0 && index < total) ? frames.get(index).thisObject() : null;
                        n.thisOut = self == null ? "null" : snap(self, DEPTH, new HashSet<>());
                    }
                }
            }
            set.resume();
        }
        out.join();
        err.join();
        StringBuilder sb = new StringBuilder("{\"oracle_stdout\":");
        sb.append(quote(stdout.toString(StandardCharsets.UTF_8)));
        sb.append(",\"cases\":[");
        for (int i = 0; i < traces.size(); i++) {
            if (i > 0) sb.append(',');
            CaseTrace t = traces.get(i);
            sb.append("{\"truncated\":").append(t.truncated).append(",\"count\":").append(t.count).append(",\"calls\":");
            nodes(sb, t.calls);
            sb.append('}');
        }
        sb.append("]}");
        Files.writeString(Path.of(argv[2]), sb.toString(), StandardCharsets.UTF_8);
    }

    static boolean skip(Method m) {
        return m.isSynthetic() || m.name().startsWith("lambda$") || m.name().startsWith("access$");
    }

    static void nodes(StringBuilder sb, List<Node> list) {
        sb.append('[');
        for (int i = 0; i < list.size(); i++) {
            Node n = list.get(i);
            if (i > 0) sb.append(',');
            sb.append("{\"c\":").append(quote(n.cls)).append(",\"m\":").append(quote(n.method))
              .append(",\"a\":").append(n.args).append(",\"ti\":").append(n.thisIn)
              .append(",\"to\":").append(n.thisOut)
              .append(",\"r\":").append(n.ret == null ? "null" : n.ret)
              .append(",\"x\":").append(n.exc == null ? "null" : quote(n.exc))
              .append(",\"k\":");
            nodes(sb, n.kids);
            sb.append('}');
        }
        sb.append(']');
    }

    static Thread drain(InputStream in, ByteArrayOutputStream sink) {
        Thread t = new Thread(() -> { try { in.transferTo(sink); } catch (IOException ignored) { } });
        t.start();
        return t;
    }

    static String simple(String name) {
        int dot = name.lastIndexOf('.');
        return dot < 0 ? name : name.substring(dot + 1);
    }

    static String snapList(List<Value> values) {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < values.size(); i++) {
            if (i > 0) sb.append(',');
            sb.append(snap(values.get(i), DEPTH, new HashSet<>()));
        }
        return sb.append(']').toString();
    }

    static Value field(ObjectReference o, String name) {
        Field f = o.referenceType().fieldByName(name);
        return f == null ? null : o.getValue(f);
    }

    static String snap(Value v, int depth, Set<Long> seen) {
        if (v == null) return "{\"t\":\"null\"}";
        if (v instanceof BooleanValue b) return "{\"t\":\"bool\",\"v\":" + b.value() + "}";
        if (v instanceof CharValue c) return "{\"t\":\"char\",\"v\":" + quote(String.valueOf(c.value())) + "}";
        if (v instanceof ByteValue || v instanceof ShortValue || v instanceof IntegerValue || v instanceof LongValue)
            return "{\"t\":\"int\",\"v\":" + ((PrimitiveValue) v).longValue() + "}";
        if (v instanceof FloatValue || v instanceof DoubleValue) {
            double d = ((PrimitiveValue) v).doubleValue();
            return "{\"t\":\"float\",\"v\":" + (Double.isFinite(d) ? Double.toString(d) : quote(Double.toString(d))) + "}";
        }
        if (v instanceof VoidValue) return "{\"t\":\"void\"}";
        if (v instanceof StringReference s) return str(s.value());
        if (v instanceof ArrayReference a) {
            String et = ((ArrayType) a.type()).componentTypeName();
            int n = a.length();
            List<Value> vals = a.getValues(0, Math.min(n, MAX_ELEMS));
            StringBuilder sb = new StringBuilder("{\"t\":\"arr\",\"et\":").append(quote(et)).append(",\"n\":").append(n).append(",\"v\":[");
            for (int i = 0; i < vals.size(); i++) {
                if (i > 0) sb.append(',');
                sb.append(depth <= 0 && !(vals.get(i) instanceof PrimitiveValue) ? ref(vals.get(i)) : snap(vals.get(i), depth - 1, seen));
            }
            return sb.append("]}").toString();
        }
        ObjectReference o = (ObjectReference) v;
        String tn = o.referenceType().name();
        // Touching objects of a class still being initialized can deadlock the debugger connection.
        if (!o.referenceType().isInitialized()) return "{\"t\":\"ref\",\"cls\":" + quote(simple(tn)) + "}";
        switch (tn) {
            case "java.lang.Integer", "java.lang.Long", "java.lang.Short", "java.lang.Byte",
                 "java.lang.Boolean", "java.lang.Character", "java.lang.Double", "java.lang.Float":
                return snap(field(o, "value"), depth, seen);
            default:
        }
        if (seen.contains(o.uniqueID())) return "{\"t\":\"cycle\",\"cls\":" + quote(simple(tn)) + "}";
        if (depth <= 0) return ref(o);
        seen.add(o.uniqueID());
        try {
            if (isThrowable(o.referenceType())) return "{\"t\":\"exc\",\"cls\":" + quote(simple(tn)) + "}";
            if (o.referenceType() instanceof ClassType ct && ct.isEnum()) return "{\"t\":\"enum\",\"v\":" + snapString(field(o, "name")) + "}";
            List<Value> items = listItems(o, tn);
            if (items != null) return seq(tn.endsWith("Set") ? "set" : "list", items, depth, seen);
            List<Value[]> entries = mapEntries(o, tn);
            if (entries != null) {
                if (tn.contains("Set")) {
                    List<Value> keys = new ArrayList<>();
                    for (Value[] kv : entries) keys.add(kv[0]);
                    return seq("set", keys, depth, seen);
                }
                StringBuilder sb = new StringBuilder("{\"t\":\"map\",\"v\":[");
                for (int i = 0; i < entries.size() && i < MAX_ELEMS; i++) {
                    if (i > 0) sb.append(',');
                    sb.append('[').append(snap(entries.get(i)[0], depth - 1, seen)).append(',')
                      .append(snap(entries.get(i)[1], depth - 1, seen)).append(']');
                }
                return sb.append("]}").toString();
            }
            if (tn.startsWith("java.") || tn.startsWith("jdk.") || tn.startsWith("sun.")) {
                if (tn.equals("java.lang.StringBuilder") || tn.equals("java.lang.StringBuffer")) return sbValue(o);
                return ref(o);
            }
            StringBuilder sb = new StringBuilder("{\"t\":\"obj\",\"cls\":").append(quote(simple(tn))).append(",\"f\":{");
            boolean first = true;
            for (Field f : o.referenceType().allFields()) {
                if (f.isStatic() || f.isSynthetic()) continue;
                if (!first) sb.append(',');
                first = false;
                sb.append(quote(f.name())).append(':').append(snap(o.getValue(f), depth - 1, seen));
            }
            return sb.append("}}").toString();
        } finally {
            seen.remove(o.uniqueID());
        }
    }

    static String sbValue(ObjectReference o) {
        // Compact strings: byte[] value plus coder (0 = LATIN1, 1 = UTF16) and count.
        Value val = field(o, "value");
        Value count = field(o, "count");
        Value coder = field(o, "coder");
        if (!(val instanceof ArrayReference a) || !(count instanceof IntegerValue c)) return ref(o);
        int n = c.value();
        boolean utf16 = coder instanceof ByteValue b && b.value() == 1;
        StringBuilder s = new StringBuilder();
        if (utf16) {
            List<Value> bytes = a.getValues(0, Math.min(a.length(), n * 2));
            for (int i = 0; i + 1 < bytes.size(); i += 2) {
                int hi = ((ByteValue) bytes.get(i)).value() & 0xff, lo = ((ByteValue) bytes.get(i + 1)).value() & 0xff;
                // HotSpot stores UTF16 in platform order; arm64/x86 are little-endian.
                s.append((char) ((lo << 8) | hi));
            }
        } else {
            for (Value b : a.getValues(0, Math.min(a.length(), n))) s.append((char) (((ByteValue) b).value() & 0xff));
        }
        return str(s.toString());
    }

    static boolean isThrowable(ReferenceType t) {
        if (!(t instanceof ClassType ct)) return false;
        for (ClassType c = ct; c != null; c = c.superclass()) if (c.name().equals("java.lang.Throwable")) return true;
        return false;
    }

    static String seq(String kind, List<Value> items, int depth, Set<Long> seen) {
        StringBuilder sb = new StringBuilder("{\"t\":\"" + kind + "\",\"n\":" + items.size() + ",\"v\":[");
        for (int i = 0; i < items.size() && i < MAX_ELEMS; i++) {
            if (i > 0) sb.append(',');
            sb.append(snap(items.get(i), depth - 1, seen));
        }
        return sb.append("]}").toString();
    }

    static String snapString(Value v) {
        return v instanceof StringReference s ? quote(s.value()) : "null";
    }

    static List<Value> listItems(ObjectReference o, String tn) {
        switch (tn) {
            case "java.util.ArrayList", "java.util.Vector": {
                Value data = field(o, "elementData");
                Value size = field(o, tn.endsWith("Vector") ? "elementCount" : "size");
                if (data instanceof ArrayReference a && size instanceof IntegerValue s)
                    return a.getValues(0, Math.min(s.value(), Math.min(a.length(), MAX_ELEMS)));
                return null;
            }
            case "java.util.Arrays$ArrayList": {
                Value data = field(o, "a");
                return data instanceof ArrayReference a ? a.getValues(0, Math.min(a.length(), MAX_ELEMS)) : null;
            }
            case "java.util.LinkedList": {
                List<Value> out = new ArrayList<>();
                Value node = field(o, "first");
                while (node instanceof ObjectReference n && out.size() < MAX_ELEMS) {
                    out.add(field(n, "item"));
                    node = field(n, "next");
                }
                return out;
            }
            case "java.util.Collections$EmptyList", "java.util.Collections$EmptySet": return new ArrayList<>();
            case "java.util.Collections$SingletonList", "java.util.Collections$SingletonSet": {
                List<Value> out = new ArrayList<>();
                out.add(field(o, "element"));
                return out;
            }
            default:
        }
        if (tn.startsWith("java.util.Collections$Unmodifiable") || tn.startsWith("java.util.Collections$Synchronized")) {
            Value inner = field(o, "list");
            if (inner == null) inner = field(o, "c");
            if (inner instanceof ObjectReference io && !(tn.contains("Map"))) {
                String itn = io.referenceType().name();
                List<Value> l = listItems(io, itn);
                if (l != null) return l;
                List<Value[]> e = mapEntries(io, itn);
                if (e != null) {
                    List<Value> keys = new ArrayList<>();
                    for (Value[] kv : e) keys.add(kv[0]);
                    return keys;
                }
            }
        }
        if (tn.startsWith("java.util.ImmutableCollections$List")) {
            Value e = field(o, "elements");
            if (e instanceof ArrayReference a) return a.getValues(0, Math.min(a.length(), MAX_ELEMS));
            List<Value> out = new ArrayList<>();
            Value e0 = field(o, "e0"), e1 = field(o, "e1");
            if (e0 != null) out.add(e0);
            if (e1 != null && !(e1 instanceof ObjectReference r && r.equals(o))) out.add(e1);
            return out;
        }
        return null;
    }

    static List<Value[]> mapEntries(ObjectReference o, String tn) {
        if (tn.equals("java.util.HashSet") || tn.equals("java.util.LinkedHashSet") || tn.equals("java.util.TreeSet")) {
            Value m = field(o, "map");
            if (m == null) m = field(o, "m");
            return m instanceof ObjectReference mo ? mapEntries(mo, mo.referenceType().name()) : null;
        }
        if (tn.startsWith("java.util.Collections$Unmodifiable") && tn.contains("Map")) {
            Value m = field(o, "m");
            return m instanceof ObjectReference mo ? mapEntries(mo, mo.referenceType().name()) : null;
        }
        List<Value[]> out = new ArrayList<>();
        if (tn.equals("java.util.LinkedHashMap")) {
            Value node = field(o, "head");
            while (node instanceof ObjectReference n && out.size() < MAX_ELEMS) {
                out.add(new Value[]{field(n, "key"), field(n, "value")});
                node = field(n, "after");
            }
            return out;
        }
        if (tn.equals("java.util.HashMap")) {
            Value table = field(o, "table");
            if (!(table instanceof ArrayReference t)) return out;
            for (Value bucket : t.getValues()) {
                Value node = bucket;
                while (node instanceof ObjectReference n && out.size() < MAX_ELEMS) {
                    out.add(new Value[]{field(n, "key"), field(n, "value")});
                    node = field(n, "next");
                }
            }
            return out;
        }
        if (tn.equals("java.util.TreeMap")) {
            inorder(field(o, "root"), out);
            return out;
        }
        return null;
    }

    static void inorder(Value node, List<Value[]> out) {
        if (!(node instanceof ObjectReference n) || out.size() >= MAX_ELEMS) return;
        inorder(field(n, "left"), out);
        out.add(new Value[]{field(n, "key"), field(n, "value")});
        inorder(field(n, "right"), out);
    }

    static String ref(Value v) {
        if (v == null) return "{\"t\":\"null\"}";
        if (v instanceof PrimitiveValue || v instanceof StringReference) return snap(v, 0, new HashSet<>());
        return "{\"t\":\"ref\",\"cls\":" + quote(simple(v.type().name())) + "}";
    }

    static String str(String s) {
        boolean cut = s.length() > MAX_STR;
        return "{\"t\":\"str\",\"v\":" + quote(cut ? s.substring(0, MAX_STR) : s) + (cut ? ",\"cut\":" + s.length() : "") + "}";
    }

    static String quote(String s) {
        StringBuilder sb = new StringBuilder("\"");
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            switch (c) {
                case '"' -> sb.append("\\\"");
                case '\\' -> sb.append("\\\\");
                default -> {
                    if (c < 0x20 || c > 0x7e) sb.append(String.format("\\u%04x", (int) c));
                    else sb.append(c);
                }
            }
        }
        return sb.append('"').toString();
    }
}
