package com.trustpay.sentinel;

import java.io.*;
import org.junit.Test;
import static org.junit.Assert.*;

public class LocalInputTest {
    @Test public void rejectOversize() {
        assertThrows(IOException.class,()->LocalExtraction.bounded(
                new ByteArrayInputStream(new byte[LocalExtraction.LIMIT+1])));
    }

    @Test public void permissionRecovery() {
        assertTrue(ReviewScreen.permissionDenied().contains("type"));
    }
}
